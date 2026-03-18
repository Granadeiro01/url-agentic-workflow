"""
src/tools/__init__.py

Tools used by the URL workflow: search_tool (Tavily), url_store_tool (SQLite).
The workflow imports directly from search_tool and url_store_tool.
"""

from langchain_core.tools import BaseTool

_ALL_TOOLS: list[BaseTool] = []


def get_tools() -> list[BaseTool]:
    """Return the list of tools available to agents (empty for URL-workflow-only codebase)."""
    return _ALL_TOOLS
