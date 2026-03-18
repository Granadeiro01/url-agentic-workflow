"""
Run the Tavily MCP server. Use with stdio so Cursor can spawn it as a subprocess.

  python -m tavily_mcp

Loads .env from the project root so TAVILY_API_KEY can be set there.
Cursor can also pass it via the MCP server env config.
"""

from pathlib import Path

_project_root = Path(__file__).resolve().parent.parent
_env_file = _project_root / ".env"
if _env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=_env_file)

from tavily_mcp.server import mcp

if __name__ == "__main__":
    mcp.run(transport="stdio")
