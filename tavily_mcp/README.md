# Tavily MCP Server

MCP server that exposes all Tavily API tools: **search**, **extract**, **crawl**, and **map**. The agent gets full access to these tools.

## Tools

| Tool | Description |
|------|-------------|
| `tavily_search` | Web search with query, max_results, search_depth, topic |
| `tavily_extract` | Extract content from one or more URLs (comma-separated) |
| `tavily_crawl` | Crawl a website with optional instructions and depth/limit |
| `tavily_map` | Map a website structure (links and pages) |

## Setup

1. **API key:** Get a key at [tavily.com](https://tavily.com). Add to `.env`:
   ```
   TAVILY_API_KEY=tvly-your-key
   ```

2. **Dependencies:** `pip install -r requirements.txt` (includes `tavily-python`).

3. **Cursor:** Copy `mcp.json.example` to `.cursor/mcp.json`. Set `command` to your project’s Python (e.g. `.venv/bin/python`) and `cwd` to the project root. The server loads `.env` from the project root, so you don’t need to put the key in `mcp.json` env. Restart Cursor.

## Run locally

```bash
python -m tavily_mcp
```

Uses stdio; Cursor connects via stdin/stdout when the server is configured in MCP.
