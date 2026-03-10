"""
src/tools/time_tool.py

Returns the current date and time.
Simple tool that forces the agent to call something external
so you can verify tool-calling works end-to-end.
"""

from datetime import datetime, timezone

from langchain_core.tools import tool


@tool
def get_current_time() -> str:
    """Return the current UTC date and time as a human-readable string."""
    now = datetime.now(timezone.utc)
    return now.strftime("Today is %A, %B %d %Y. The UTC time is %H:%M.")
