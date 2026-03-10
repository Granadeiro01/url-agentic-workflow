"""
run_phase2.py – Entrypoint for Phase 2: Writer → Critic

Usage:
    python run_phase2.py "Summarize the key benefits of agentic workflows"
    python run_phase2.py "Summarize what LangGraph does in 3 bullet points"
"""

import sys

from config.env import load_env, require_keys
from config.llm import get_llm, get_llm_provider
from src.graph_two_agents import build_writer_critic_graph, run_writer_critic

DEFAULT_PROMPT = "Summarize the concept of multi-agent orchestration in 3 bullet points."


def main() -> None:
    load_env()

    provider = get_llm_provider()
    if provider in ("openai", "anthropic", "groq", "google"):
        require_keys([provider])

    user_prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else DEFAULT_PROMPT

    llm = get_llm()
    graph = build_writer_critic_graph(llm)

    print(f"\nPrompt : {user_prompt}")
    print("─" * 50)
    result = run_writer_critic(graph, user_prompt)
    print(f"Draft  : {result}\n")


if __name__ == "__main__":
    main()
