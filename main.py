"""
main.py – Entrypoint for Phase 1

Usage:
    python main.py
    python main.py "What time is it right now?"
    python main.py "Search for the latest news on AI agents"
"""

import sys

from config.env import load_env, require_keys
from config.llm import get_llm, get_llm_provider
from src.tools import get_tools
from src.graph import build_graph, run

DEFAULT_PROMPT = "What day and time is it right now?"


def main() -> None:
    # 1. Load .env into the process environment
    load_env()

    # 2. Validate API key for the chosen provider (openai/anthropic need a key; local does not)
    provider = get_llm_provider()
    if provider in ("openai", "anthropic", "groq", "google"):
        require_keys([provider])

    # 3. Get the user's prompt (CLI arg or default)
    user_prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else DEFAULT_PROMPT

    # 4. Build the agent graph (provider-agnostic: graph only receives the LLM)
    llm = get_llm()
    tools = get_tools()
    graph = build_graph(llm=llm, tools=tools)

    # 5. Run and print
    print(f"\nPrompt : {user_prompt}")
    print("─" * 50)
    response = run(graph, user_prompt)
    print(f"Agent  : {response}\n")


if __name__ == "__main__":
    main()
