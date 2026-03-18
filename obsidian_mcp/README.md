# Obsidian MCP Server

MCP server that exposes your Obsidian vault to MCP clients (e.g. Cursor). The agent only gets the tools you enable.

## Modes

- **API mode (recommended)**: Use the [Obsidian Local REST API](https://github.com/coddingtonbear/obsidian-local-rest-api) plugin. Set `OBSIDIAN_API_URL` (e.g. `http://127.0.0.1:27123`) and `OBSIDIAN_API_KEY`. Obsidian must be running. **Defaults to read-only** (list, read, search only).
- **File mode**: Set `OBSIDIAN_VAULT_PATH` to your vault folder. No Obsidian app needed; reads/writes markdown on disk. All tools enabled by default unless you set `OBSIDIAN_TOOLS_ENABLED`.

## Tools

| Tool | Description | Typical use |
|------|-------------|-------------|
| `list_notes` | List `.md` files (optionally in a folder) | Browse vault structure |
| `read_note` | Read full content of one note | Get note body |
| `search_vault` | Full-text search in note contents | Find notes by keyword |
| `create_note` | Create a new note (fails if exists) | Write-only |
| `append_to_note` | Append content to a note (or create it) | Write-only |
| `update_note` | Overwrite a note (fails if missing) | Write-only |

**Read-only setup**: set `OBSIDIAN_TOOLS_ENABLED=list_notes,read_note,search_vault` so the agent cannot change notes.

## Setup

1. **Install deps** (in the project venv):
   ```bash
   pip install -r requirements.txt
   ```

2. **Obsidian**: Install the **Local REST API** plugin and note the API key (Settings → Community plugins → Local REST API). Use HTTP (e.g. port 27123) or HTTPS (27124) and ensure the server is running.

3. **Set env** (in `.env` or in Cursor MCP server env):
   - **API mode**: `OBSIDIAN_API_URL` (e.g. `http://127.0.0.1:27123`) and `OBSIDIAN_API_KEY`. If `OBSIDIAN_TOOLS_ENABLED` is unset, only read-only tools are enabled.
   - **File mode**: `OBSIDIAN_VAULT_PATH` — absolute path to your vault folder. Optionally `OBSIDIAN_TOOLS_ENABLED`.

4. **Register with Cursor**:
   - Copy `mcp.json.example` from the project root to `.cursor/mcp.json`.
   - In `.cursor/mcp.json`:
     - Set `command` to your project venv Python, e.g. `"<project-path>/.venv/bin/python"`.
     - Set `cwd` to the project root (where `obsidian_mcp` is a package).
     - Set `env.OBSIDIAN_VAULT_PATH` to your vault path.
     - Set `env.OBSIDIAN_TOOLS_ENABLED` if you want to limit tools (e.g. read-only).
   - Restart Cursor so it picks up the MCP server.

## Run locally (optional)

```bash
# From project root, with .env containing OBSIDIAN_VAULT_PATH
python -m obsidian_mcp
```

The server uses stdio; when run by Cursor, Cursor connects via stdin/stdout.

## How to test

1. In Cursor, open a chat and confirm the Obsidian tools appear (e.g. "list_notes", "read_note").
2. Ask the agent to list notes in your vault or search for a term; it should call the MCP tools and return results.
