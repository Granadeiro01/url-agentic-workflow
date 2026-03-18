"""
URL collection workflow: search queries from file → search → (optional score) → filter → persist.

Graph shape: query_builder → search → evaluator or passthrough → filter → persist → END.
When use_evaluator is False, the evaluator is skipped and we use passthrough (no LLM); filter keeps all or caps.
Persistence is SQLite in repo; no Obsidian.
"""

import os
import sys
from pathlib import Path

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict

from src.prompts import URL_SCORER_PROMPT
from src.tools.search_tool import tavily_search_for_workflow
from src.tools.url_store_tool import append_to_database

DEFAULT_THRESHOLD = 3
MAX_URLS_PER_QUERY = 15
SCORE_BATCH_SIZE = 8
MAX_FILTERED_WHEN_NO_SCORE = 50

_QUERIES_FILE_DEFAULT = "configs/queries.txt"
_REPO_ROOT = Path(__file__).resolve().parent.parent


def _resolve_queries_path() -> Path:
    env_val = os.environ.get("URL_WORKFLOW_QUERIES_PATH", "").strip()
    if not env_val:
        return _REPO_ROOT / _QUERIES_FILE_DEFAULT
    p = Path(env_val)
    return p if p.is_absolute() else _REPO_ROOT / p


class URLWorkflowState(TypedDict):
    user_intent: str
    search_queries: list[str]
    urls_with_snippets: list[dict]
    scored_urls: list[dict]
    filtered_urls: list[dict]
    threshold: int
    use_evaluator: bool
    persisted_count: int


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------


def query_builder_node(state: URLWorkflowState) -> dict:
    """Read queries from file; fall back to user_intent if file missing/empty."""
    queries_path = _resolve_queries_path()
    queries_from_file: list[str] = []
    try:
        raw = queries_path.read_text(encoding="utf-8")
        queries_from_file = [line.strip() for line in raw.splitlines() if line.strip()]
    except OSError:
        print(f"Warning: could not read queries file '{queries_path}'; falling back to intent.", file=sys.stderr)

    if queries_from_file:
        return {"search_queries": queries_from_file}

    intent_stripped = (state.get("user_intent") or "").strip()
    return {"search_queries": [intent_stripped] if intent_stripped else []}


def search_node(state: URLWorkflowState) -> dict:
    """Call Tavily per query; cap total results; write urls_with_snippets."""
    queries = state.get("search_queries") or []
    results: list[dict] = []
    for q in queries:
        items = tavily_search_for_workflow(q, max_results=MAX_URLS_PER_QUERY)
        for item in items:
            url = item.get("url", "").strip()
            if not url:
                continue
            snippet = item.get("snippet") or "(no snippet)"
            results.append({"url": url, "snippet": snippet, "source_query": q})
            if len(results) >= MAX_URLS_PER_QUERY:
                break
        if len(results) >= MAX_URLS_PER_QUERY:
            break
    return {"urls_with_snippets": results}


def _route_after_search(state: URLWorkflowState) -> str:
    """After search: go to evaluator or passthrough."""
    return "evaluator" if state.get("use_evaluator") else "passthrough"


def passthrough_node(state: URLWorkflowState) -> dict:
    """Copy urls_with_snippets to scored_urls with score/reason None (no LLM)."""
    items = state.get("urls_with_snippets") or []
    scored = [{**u, "score": None, "reason": None} for u in items]
    return {"scored_urls": scored}


def filter_node(state: URLWorkflowState) -> dict:
    """Keep score >= threshold when scores present; else keep all up to cap."""
    scored = state.get("scored_urls") or []
    threshold = state.get("threshold") or DEFAULT_THRESHOLD
    has_scores = any(s.get("score") is not None for s in scored)
    if has_scores:
        filtered = [s for s in scored if (s.get("score") or 0) >= threshold]
    else:
        filtered = scored[:MAX_FILTERED_WHEN_NO_SCORE]
    return {"filtered_urls": filtered}


def persist_node(state: URLWorkflowState) -> dict:
    """Append each filtered item to SQLite; return persisted_count."""
    items = state.get("filtered_urls") or []
    for item in items:
        append_to_database(
            url=item["url"],
            score=item.get("score"),
            reason=item.get("reason"),
            source_query=item.get("source_query", ""),
        )
    return {"persisted_count": len(items)}


# ---------------------------------------------------------------------------
# Graph build (evaluator closes over llm)
# ---------------------------------------------------------------------------


def build_url_workflow_graph(llm: BaseChatModel, use_evaluator: bool):
    """Build the URL workflow graph. use_evaluator controls whether we run the LLM scorer."""

    def evaluator_node(state: URLWorkflowState) -> dict:
        """Batch-score URLs with LLM; write scored_urls. Parses lines in order to match batch items."""
        prompt = state.get("user_intent") or ""
        items = state.get("urls_with_snippets") or []
        if not items:
            return {"scored_urls": []}
        scored: list[dict] = []
        for i in range(0, len(items), SCORE_BATCH_SIZE):
            batch = items[i : i + SCORE_BATCH_SIZE]
            lines = [
                f"- URL: {u['url']}\n  Snippet: {u['snippet'][:200]}"
                for u in batch
            ]
            batch_text = "\n".join(lines)
            msg = (
                f"User request: {prompt}\n\n"
                "Score each URL below (1-5) and one short reason. "
                "Output exactly one line per URL in the format: URL | score | reason\n\n"
                f"{batch_text}"
            )
            messages = [
                SystemMessage(content=URL_SCORER_PROMPT),
                HumanMessage(content=msg),
            ]
            response = llm.invoke(messages)
            text = (response.content or "").strip()
            parsed_lines = []
            for line in text.splitlines():
                line = line.strip()
                if not line or "|" not in line:
                    continue
                parts = [p.strip() for p in line.split("|", 2)]
                if len(parts) >= 3:
                    try:
                        parsed_lines.append((int(parts[1]), parts[2][:500] if parts[2] else None))
                    except ValueError:
                        parsed_lines.append((None, None))
            for j, batch_item in enumerate(batch):
                score_val, reason_val = parsed_lines[j] if j < len(parsed_lines) else (None, None)
                scored.append({**batch_item, "score": score_val, "reason": reason_val})
        return {"scored_urls": scored}

    graph = StateGraph(URLWorkflowState)
    graph.add_node("query_builder", query_builder_node)
    graph.add_node("search", search_node)
    graph.add_node("evaluator", evaluator_node)
    graph.add_node("passthrough", passthrough_node)
    graph.add_node("filter", filter_node)
    graph.add_node("persist", persist_node)

    graph.set_entry_point("query_builder")
    graph.add_edge("query_builder", "search")
    graph.add_conditional_edges("search", _route_after_search, {"evaluator": "evaluator", "passthrough": "passthrough"})
    graph.add_edge("evaluator", "filter")
    graph.add_edge("passthrough", "filter")
    graph.add_edge("filter", "persist")
    graph.add_edge("persist", END)

    return graph.compile()
