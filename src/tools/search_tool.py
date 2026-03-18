"""
src/tools/search_tool.py

Search utilities for the agentic workflow.

- web_search: LangChain stub tool (kept for agent / Phase 1 use).
- tavily_search_for_workflow: real Tavily-backed function used by the URL
  collection graph (src/graph_url_workflow.py search_node). Returns a list
  of {url, snippet} dicts; never raises silently.
"""

from langchain_core.tools import tool


@tool
def web_search(query: str) -> str:
    """
    Search the web for the given query and return a short summary.

    Args:
        query: The search query to look up.
    """
    return (
        f"[Stub] Search results for '{query}':\n"
        "No real search API is connected yet. "
        "Replace this stub in src/tools/search_tool.py."
    )


_SNIPPET_MAX = 400


def tavily_search_for_workflow(query: str, max_results: int = 10) -> list[dict]:
    """
    Call the Tavily search API and return a list of {url, snippet} dicts.

    Args:
        query: Search query string.
        max_results: Maximum number of results to request from Tavily.

    Returns:
        List of dicts with keys "url" (str) and "snippet" (str, ≤ _SNIPPET_MAX chars).
        Returns an empty list if Tavily returns no results.

    Raises:
        RuntimeError: If TAVILY_API_KEY is missing, or if the API returns an error.
    """
    from tavily import TavilyClient

    from config.env import get_api_key

    api_key = get_api_key("tavily")

    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth="basic",
            topic="general",
        )
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "rate" in msg.lower():
            raise RuntimeError("Tavily rate limit exceeded. Try again later.") from exc
        raise RuntimeError(f"Tavily API error: {msg}") from exc

    raw_results = response.get("results") if isinstance(response, dict) else []
    if not raw_results:
        return []

    items: list[dict] = []
    for r in raw_results:
        url = r.get("url", "").strip()
        if not url:
            continue
        raw_snippet = r.get("content") or r.get("title") or ""
        snippet = str(raw_snippet)[:_SNIPPET_MAX]
        items.append({"url": url, "snippet": snippet})

    return items
