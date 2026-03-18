"""
Obsidian MCP server config.

- API mode: set OBSIDIAN_API_URL and OBSIDIAN_API_KEY (Obsidian Local REST API).
- File mode: set OBSIDIAN_VAULT_PATH (direct file access).
- OBSIDIAN_TOOLS_ENABLED: comma-separated tool names; if unset, defaults to read-only when using API.
"""

import os
from pathlib import Path

# All tool names this server can expose. Enable/disable via OBSIDIAN_TOOLS_ENABLED.
ALL_TOOLS = frozenset({
    "list_notes",
    "read_note",
    "search_vault",
    "create_note",
    "append_to_note",
    "update_note",
})

READ_ONLY_TOOLS = frozenset({"list_notes", "read_note", "search_vault"})

_ENABLED: frozenset[str] | None = None


def get_api_config() -> tuple[str, str] | None:
    """
    If OBSIDIAN_API_URL and OBSIDIAN_API_KEY are set, return (base_url, api_key).
    Otherwise return None (use file-based vault).
    """
    url = os.environ.get("OBSIDIAN_API_URL", "").strip().rstrip("/")
    key = os.environ.get("OBSIDIAN_API_KEY", "").strip()
    if url and key:
        return (url, key)
    return None


def get_vault_path() -> Path:
    """Vault root directory. Required when not using API mode."""
    raw = os.environ.get("OBSIDIAN_VAULT_PATH", "").strip()
    if not raw:
        raise RuntimeError(
            "OBSIDIAN_VAULT_PATH is not set. "
            "Set it in .env or in Cursor MCP server env to your Obsidian vault folder, "
            "or use Obsidian Local REST API with OBSIDIAN_API_URL and OBSIDIAN_API_KEY."
        )
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise RuntimeError(f"OBSIDIAN_VAULT_PATH is not a directory: {path}")
    return path


def get_enabled_tools() -> frozenset[str]:
    """
    Which tools are enabled. Only these will be registered with MCP.

    Set OBSIDIAN_TOOLS_ENABLED to a comma-separated list, e.g.:
      list_notes,read_note,search_vault
    If unset or empty: when using API mode, default to read-only tools;
    otherwise all tools are enabled.
    """
    global _ENABLED
    if _ENABLED is not None:
        return _ENABLED
    raw = os.environ.get("OBSIDIAN_TOOLS_ENABLED", "").strip().lower()
    if not raw:
        # Default to read-only when using Obsidian Local REST API
        _ENABLED = READ_ONLY_TOOLS if get_api_config() else ALL_TOOLS
        return _ENABLED
    requested = {s.strip() for s in raw.split(",") if s.strip()}
    unknown = requested - ALL_TOOLS
    if unknown:
        raise RuntimeError(
            f"Unknown OBSIDIAN_TOOLS_ENABLED: {sorted(unknown)}. "
            f"Valid: {sorted(ALL_TOOLS)}"
        )
    _ENABLED = frozenset(requested)
    return _ENABLED


def is_tool_enabled(name: str) -> bool:
    return name in get_enabled_tools()
