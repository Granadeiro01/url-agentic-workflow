"""
src/tools/__init__.py

Single source of truth for which tools the agent can call.
To add a new tool:
  1. Create src/tools/my_tool.py with a @tool-decorated function.
  2. Import it here and append it to _ALL_TOOLS.
"""

from langchain_core.tools import BaseTool

from src.tools.time_tool import get_current_time
from src.tools.search_tool import web_search

_ALL_TOOLS: list[BaseTool] = [
    get_current_time,
    web_search,
]


def get_tools() -> list[BaseTool]:
    """Return the full list of tools available to agents."""
    return _ALL_TOOLS
