"""
Run the Obsidian MCP server. Use with stdio so Cursor can spawn it as a subprocess.

  python -m obsidian_mcp

Loads .env from the project root so OBSIDIAN_VAULT_PATH and OBSIDIAN_TOOLS_ENABLED
can be set there. Cursor can also pass these via the MCP server env config.
"""

from pathlib import Path

# Load .env from project root (parent of obsidian_mcp package)
_project_root = Path(__file__).resolve().parent.parent
_env_file = _project_root / ".env"
if _env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=_env_file)

from obsidian_mcp.server import mcp

if __name__ == "__main__":
    # stdio is the default when run as subprocess; Cursor communicates over stdin/stdout
    mcp.run(transport="stdio")
