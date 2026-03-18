"""
One-off script to create the Tavily integration Jira ticket.

Uses ATLASSIAN_* from .env (same as jira_mcp). Run from repo root:
  python scripts/create_tavily_jira_ticket.py --project-key YOUR_PROJECT_KEY
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Project root
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))

# Load .env before importing jira_mcp (which reads env)
_env = root / ".env"
if _env.exists():
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=_env)

import httpx

from jira_mcp.api import _auth, create_issue
from jira_mcp.config import get_jira_config


async def list_projects() -> list[dict]:
    """GET /rest/api/3/project to list project keys."""
    base_url, email, token = get_jira_config()
    auth = _auth(email, token)
    url = f"{base_url.rstrip('/')}/rest/api/3/project"
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, headers={"Accept": "application/json", "Authorization": auth})
        r.raise_for_status()
        data = r.json()
        return data if isinstance(data, list) else []


SUMMARY = "Integrate Tavily API for URL collection workflow"

DESCRIPTION = """h2. Description
The URL workflow (run_url_workflow.py → src/graph_url_workflow.py) currently uses a stub in src/tools/search_tool.py: web_search returns a placeholder string. The graph's *search_node* calls web_search.invoke({{"query": q}}) and turns that single string into one fake result per query. We need to replace this with *Tavily* so each query returns real URLs and snippets.

*Scope:* Make the URL workflow use Tavily. Do not change the graph shape or the evaluator/persist logic.

h2. Acceptance criteria
# Tavily configured via env (TAVILY_API_KEY). .env.example documents it. Missing key → clear error.
# For each query, search step calls Tavily and receives a list of results (url, snippet). search_node still produces urls_with_snippets with keys url, snippet, source_query; capping unchanged.
# Running run_url_workflow.py "CISA cybersecurity advisories 2025" --no-evaluate persists *real* URLs to data/collected_urls.db.
# If Phase 1 agent uses web_search, it continues to work (same tool or explicitly scoped).
# Edge cases handled or documented: missing key, API errors, empty results, rate limits, malformed response.

h2. Tasks
* Add Tavily dependency and TAVILY_API_KEY to .env.example; validate key at use.
* Implement function that calls Tavily (query, max_results) and returns list of {{url, snippet}}.
* In graph_url_workflow search_node: call Tavily-backed function per query; map to {{url, snippet, source_query}}; apply cap.
* If Tavily returns zero results for a query: append no items; pipeline does not break.
* Error handling: missing/invalid key, 4xx/5xx, timeout, rate limit, empty/malformed response → clear fail or graceful degrade.

h2. Edge cases
| Case | Desired behavior |
| Missing TAVILY_API_KEY | Raise clear error before calling API. |
| Tavily 4xx/5xx | Catch; re-raise or log with short message; fail the run. |
| Timeout | Use 10–30s timeout; on timeout fail with clear message. |
| Rate limit (429) | Fail with "Tavily rate limit exceeded". No tight retry. |
| Empty results | Valid outcome; append no items for that query. |
| Malformed response | Skip or default missing url/snippet; do not persist empty URL. |
| Snippet not string | Coerce to str or default ""; cap length. |

h2. Out of scope
MCP-based Tavily; changing evaluator/filter/persist; retry/backoff; caching.

h2. References
* Current stub: src/tools/search_tool.py (web_search)
* Caller: src/graph_url_workflow.py search_node
* Config pattern: config/env.py
"""


async def main() -> None:
    parser = argparse.ArgumentParser(description="Create Tavily integration Jira ticket")
    parser.add_argument("--project-key", help="Jira project key (e.g. RESEARCH, PROJ)")
    parser.add_argument("--issue-type", default="Task", help="Issue type (default: Task)")
    parser.add_argument("--list-projects", action="store_true", help="List project keys and exit")
    args = parser.parse_args()

    if args.list_projects:
        projects = await list_projects()
        for p in projects:
            print(p.get("key", ""), p.get("name", ""))
        return

    if not args.project_key:
        print("Error: --project-key required (or use --list-projects to see keys)")
        sys.exit(1)

    base_url, email, token = get_jira_config()
    auth = _auth(email, token)

    try:
        result = await create_issue(
            base_url,
            auth,
            project_key=args.project_key,
            summary=SUMMARY,
            issue_type_name=args.issue_type,
            description=DESCRIPTION,
        )
    except httpx.HTTPStatusError as e:
        print(f"Jira API error: {e.response.status_code}")
        print(e.response.text or str(e))
        sys.exit(1)

    key = result.get("key") or result.get("id") or str(result)
    print(f"Created: {key}")
    print(f"URL: {base_url}/browse/{key}")


if __name__ == "__main__":
    asyncio.run(main())
