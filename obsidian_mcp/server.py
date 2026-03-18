"""
Obsidian MCP server: exposes vault tools to MCP clients (e.g. Cursor).

Uses Obsidian Local REST API when OBSIDIAN_API_URL and OBSIDIAN_API_KEY are set;
otherwise uses file-based access with OBSIDIAN_VAULT_PATH.
Tools are enabled/disabled via OBSIDIAN_TOOLS_ENABLED (defaults to read-only when using API).
"""

import json
from mcp.server.fastmcp import FastMCP

from obsidian_mcp.config import get_api_config, get_vault_path, is_tool_enabled
from obsidian_mcp import api as obs_api
from obsidian_mcp import vault

# FastMCP app; name is shown in MCP clients
mcp = FastMCP(
    "Obsidian Vault",
    json_response=True,
)


def _api():
    """Lazy API config; only used when API mode is enabled."""
    cfg = get_api_config()
    if cfg is None:
        raise RuntimeError("Obsidian API not configured. Set OBSIDIAN_API_URL and OBSIDIAN_API_KEY.")
    return cfg


def _vault():
    """Lazy vault path for file mode."""
    return get_vault_path()


def _use_api() -> bool:
    return get_api_config() is not None


# --- Read tools ---

if is_tool_enabled("list_notes"):

    @mcp.tool()
    def list_notes(
        folder: str = "",
        recursive: bool = True,
    ) -> str:
        """List markdown notes in the vault. folder: subfolder relative to vault (e.g. '' or 'Projects'). recursive: include subfolders."""
        if _use_api():
            url, key = _api()
            items = obs_api.list_notes(url, key, folder=folder, recursive=recursive)
        else:
            items = vault.list_notes(_vault(), folder=folder, recursive=recursive)
        return json.dumps(items, indent=2)

if is_tool_enabled("read_note"):

    @mcp.tool()
    def read_note(path: str) -> str:
        """Read the full content of a note. path: relative path from vault root (e.g. 'Projects/MyNote.md' or 'MyNote')."""
        if _use_api():
            url, key = _api()
            return obs_api.read_note(url, key, path)
        return vault.read_note(_vault(), path)

if is_tool_enabled("search_vault"):

    @mcp.tool()
    def search_vault(
        query: str,
        folder: str = "",
        case_sensitive: bool = False,
    ) -> str:
        """Search note contents for plain text. query: text to find. folder/case_sensitive apply only in file mode; with API, vault-wide search is used."""
        if _use_api():
            url, key = _api()
            results = obs_api.search_vault(url, key, query=query)
        else:
            results = vault.search_vault(
                _vault(), query=query, folder=folder, case_sensitive=case_sensitive
            )
        return json.dumps(results, indent=2)


# --- Write tools (only when enabled and in file mode; API write not implemented) ---

if is_tool_enabled("create_note"):

    @mcp.tool()
    def create_note(path: str, content: str) -> str:
        """Create a new note. path: relative path (e.g. 'Projects/NewNote.md'). content: full markdown body. Only in file mode; not supported over API."""
        if _use_api():
            return "Create note is not available in API (read-only) mode."
        return vault.create_note(_vault(), path, content)

if is_tool_enabled("append_to_note"):

    @mcp.tool()
    def append_to_note(path: str, content: str) -> str:
        """Append content to the end of a note. Only in file mode; not supported over API."""
        if _use_api():
            return "Append to note is not available in API (read-only) mode."
        vault.append_to_note(_vault(), path, content)
        return "Appended."

if is_tool_enabled("update_note"):

    @mcp.tool()
    def update_note(path: str, content: str) -> str:
        """Overwrite a note entirely. Only in file mode; not supported over API."""
        if _use_api():
            return "Update note is not available in API (read-only) mode."
        vault.update_note(_vault(), path, content)
        return "Updated."
