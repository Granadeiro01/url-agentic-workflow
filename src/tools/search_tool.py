"""
src/tools/search_tool.py

A stub search tool – returns a placeholder result for now.

Replace the body of `web_search` with a real search API call
(e.g. Tavily, SerpAPI, or DuckDuckGo) when you're ready.
"""

from langchain_core.tools import tool


@tool
def web_search(query: str) -> str:
    """
    Search the web for the given query and return a short summary.

    Args:
        query: The search query to look up.
    """
    # Stub: replace with a real search API call later.
    # Example real implementation with Tavily:
    #   from langchain_community.tools.tavily_search import TavilySearchResults
    #   ...
    return (
        f"[Stub] Search results for '{query}':\n"
        "No real search API is connected yet. "
        "Replace this stub in src/tools/search_tool.py."
    )
