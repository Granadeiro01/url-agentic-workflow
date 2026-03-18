"""
Tavily MCP server config.

Requires in .env (or MCP server env):
- TAVILY_API_KEY: API key from https://tavily.com (e.g. tvly-...)
"""

import os


def get_tavily_api_key() -> str:
    """Return TAVILY_API_KEY from env. Raises if missing or empty."""
    key = os.environ.get("TAVILY_API_KEY", "").strip().strip('"')
    if not key:
        raise RuntimeError(
            "TAVILY_API_KEY is not set. Set it in .env or in Cursor MCP server env. "
            "Get a key at https://tavily.com"
        )
    return key
