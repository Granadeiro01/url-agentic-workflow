# Agentic Orchestration

A multi-layer agentic workflow built with LangGraph and Python.

## Phases

| Phase | What it does | File |
|-------|-------------|------|
| 1 | Single agent + tools | `src/graph.py` |
| 2 | Writer → Critic (with revision loop) | `src/graph_two_agents.py` |
| 3 | Orchestrator + Writer + Critic + Executor | `src/graph_orchestrated.py` *(coming)* |

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up env and API key
cp .env.example .env
# Open .env: set LLM_PROVIDER (anthropic | openai | local) and the matching key

# 4. Run
python main.py
# or pass a custom prompt:
python main.py "What time is it right now?"
```

## Running Phase 2 (Writer → Critic)

```bash
python run_phase2.py "Summarize the key benefits of agentic workflows"
```

The Writer drafts a summary; the Critic reviews it (strict: clarity, accuracy, structure, tone, completeness, conciseness). If the Critic says REVISE, the Writer rewrites (up to 2 revisions). The final approved draft is printed.

## Project layout

```
.
├── config/
│   ├── env.py              # Load .env, get_api_key(), require_keys()
│   └── llm.py              # get_llm() – build chat model from LLM_PROVIDER
├── src/
│   ├── agents.py           # Reusable make_agent_node() factory (used by all graphs)
│   ├── prompts.py          # Centralized prompt registry (WRITER_PROMPT, CRITIC_PROMPT, …)
│   ├── graph.py            # Phase 1: single agent + tools
│   ├── graph_two_agents.py # Phase 2: Writer → Critic with revision loop
│   └── tools/
│       ├── __init__.py     # get_tools() – collects all tools for the agent
│       ├── time_tool.py
│       └── search_tool.py
├── main.py                 # Phase 1 entrypoint
├── run_phase2.py           # Phase 2 entrypoint
├── .env.example
├── .env                    # Your real secrets (gitignored)
└── requirements.txt
```

## Adding more tools

1. Create `src/tools/my_tool.py` with a `@tool`-decorated function.
2. Import and add it to the list in `src/tools/__init__.py`.
3. The agent will automatically be able to call it.

## Adding MCP integrations (Jira, Obsidian, etc.)

1. Add the relevant API token/URL to `.env` (use `.env.example` as template).
2. Create an MCP client module and wrap its capabilities as LangChain tools.
3. Add those tools to `get_tools()` in `src/tools/__init__.py`.
