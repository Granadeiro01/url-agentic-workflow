# Agentic Orchestration

URL collection workflow: search the web (Tavily), optionally score results with an LLM, filter, and persist to a local SQLite DB. Built with LangGraph and Python.

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up env
cp .env.example .env
# For URL workflow with scoring: set LLM_PROVIDER=groq and GROQ_API_KEY (recommended).
# For search only: set TAVILY_API_KEY. See .env.example for all options.
```

## Push to GitHub (this repo only)

This project is set up to use your **personal** GitHub for push/pull only, without linking your Cursor/company account to GitHub globally.

1. In `.env`, set `GITHUB_USERNAME` and `GITHUB_PAT` (Personal Access Token with `repo` scope).
2. One-time: the repo-local credential helper is already configured; it reads those vars from `.env` when Git talks to GitHub.
3. From the repo root: `git push -u origin main` (or your branch). No global Git credential is used.

On another machine: clone the repo, copy `.env` with your `GITHUB_USERNAME` and `GITHUB_PAT`, then run once:
`git config --local credential.helper "!pwsh -NoProfile -File scripts/git_credential_from_env.ps1"`  
(Linux/Mac: use a small shell wrapper that reads `.env` and echoes `username`/`password`, or use the same script with `pwsh` if available.)

## URL collection workflow

Reads search queries from `configs/queries.txt` (one per line), runs one Tavily search per query, optionally scores results with an LLM, filters by score, and persists URLs to `data/collected_urls.db`.

### Two inputs

| Input | Source | Used by |
|---|---|---|
| Search queries | `configs/queries.txt`, one per line | Tavily search |
| User intent | CLI positional argument | LLM evaluator (scoring prompt) |

The intent is **not** sent to Tavily. Queries come exclusively from the file.

### Usage

```bash
# With LLM scoring – intent is mandatory
python3 run_url_workflow.py "Cyber incident 2017 to CAC 40 firms"

# Without scoring – intent is optional; all found URLs are persisted
python3 run_url_workflow.py "ransomware incidents 2025" --no-evaluate

# Run 10 times per cycle, then ask for permission to continue
python3 run_url_workflow.py "Cyber incident 2017 to CAC 40 firms" --cycle
```

### Queries file

Edit `configs/queries.txt` with one search query per line (recommended: 2–5 lines). Blank lines are ignored.

```
cyber attack CAC 40 companies 2017
cybersecurity incident France 2017
data breach French listed company 2017
```

Override the path with the env variable `URL_WORKFLOW_QUERIES_PATH` (absolute or relative to repo root).

**Fallback:** if the file is missing or empty, the script falls back to using the intent as a single search query. If both the file and the intent are empty (or `--no-evaluate` is used with no intent), zero searches are performed.

### Intent and mandatory check

- When the evaluator is on (default): **intent is mandatory**. Running with an empty intent exits with an error.
- With `--no-evaluate`: intent is optional (only the queries file drives the search).

The evaluator works with any configured LLM. Groq (`LLM_PROVIDER=groq`) is recommended: fast and low-cost.

## Project layout

```
.
├── config/
│   ├── env.py              # Load .env, get_api_key(), require_keys()
│   └── llm.py              # get_llm() – build chat model from LLM_PROVIDER
├── configs/
│   └── queries.txt         # Search queries, one per line (read by query_builder node)
├── src/
│   ├── prompts.py          # URL_SCORER_PROMPT
│   ├── graph_url_workflow.py
│   └── tools/
│       ├── __init__.py
│       ├── search_tool.py   # Tavily search for workflow
│       └── url_store_tool.py
├── run_url_workflow.py     # Entrypoint
├── .env.example
├── .env                    # Your real secrets (gitignored)
└── requirements.txt
```

## Obsidian MCP server

An MCP server for your Obsidian vault lives in `obsidian_mcp/`. It gives the agent configurable tools (list, read, search, create, append, update notes). You choose which tools are enabled via `OBSIDIAN_TOOLS_ENABLED` (e.g. read-only: `list_notes,read_note,search_vault`).

- **Setup**: See [obsidian_mcp/README.md](obsidian_mcp/README.md). Copy `mcp.json.example` to `.cursor/mcp.json` and set your vault path and optional tool list; restart Cursor.

## Adding other MCP integrations (Jira, etc.)

1. Add the relevant API token/URL to `.env` (use `.env.example` as template).
2. Create an MCP client module and wrap its capabilities as LangChain tools.
3. Add those tools to `get_tools()` in `src/tools/__init__.py` if you extend the workflow to use agents.
