"""
Run the URL collection workflow: search queries from file → search → (optional score) → filter → persist.

Search queries are read from configs/queries.txt (one per line). The positional argument is user intent,
used only by the evaluator for relevance scoring – it is NOT sent to Tavily.

Usage:
  python run_url_workflow.py "<intent>"
  python run_url_workflow.py "Cyber incident 2017 CAC 40 firms"
  python run_url_workflow.py "ransomware incidents" --no-evaluate
  python run_url_workflow.py "ransomware incidents" --no-evaluate --cycle
"""

import argparse
import sys
from pathlib import Path

# Project root
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.env import load_env, require_keys
from config.llm import get_llm, get_llm_provider
from src.graph_url_workflow import build_url_workflow_graph

DEFAULT_THRESHOLD = 3
MAX_RUNS_PER_CYCLE = 10


def main() -> None:
    load_env()
    parser = argparse.ArgumentParser(description="URL collection workflow: search, optional score, persist to data/collected_urls.db")
    parser.add_argument(
        "intent",
        help=(
            "User intent for relevance scoring (e.g. 'Cyber incident 2017 to CAC 40 firms'). "
            "Not used for building search queries. Mandatory unless --no-evaluate."
        ),
    )
    parser.add_argument("--no-evaluate", action="store_true", help="Skip LLM scoring; persist all found URLs (deterministic)")
    parser.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD, help="Min score to keep when evaluator runs (default 3)")
    parser.add_argument("--cycle", action="store_true", default=False, help=f"Run {MAX_RUNS_PER_CYCLE} graph runs per cycle, then ask permission to continue")
    args = parser.parse_args()

    use_evaluator = not args.no_evaluate

    if use_evaluator and (args.intent or "").strip() == "":
        print(
            "Error: Intent is mandatory when running with the evaluator. "
            "Provide a non-empty intent or use --no-evaluate to skip scoring.",
            file=sys.stderr,
        )
        sys.exit(1)

    provider = get_llm_provider()
    if use_evaluator and provider != "local":
        require_keys(["tavily", provider])
    else:
        require_keys(["tavily"])

    llm = get_llm()
    graph = build_url_workflow_graph(llm, use_evaluator)

    initial_state = {
        "user_intent": args.intent,
        "search_queries": [],
        "urls_with_snippets": [],
        "scored_urls": [],
        "filtered_urls": [],
        "threshold": args.threshold,
        "use_evaluator": use_evaluator,
        "persisted_count": 0,
    }

    if not args.cycle:
        # Single-run path: unchanged behavior.
        final_state = graph.invoke(initial_state)
        count = final_state.get("persisted_count", 0)
        print(f"Persisted {count} URL(s) to data/collected_urls.db")
        return

    # Cycle path: run MAX_RUNS_PER_CYCLE times, then ask permission.
    # initial_state is never mutated; graph.invoke() returns a new state each call.
    n = MAX_RUNS_PER_CYCLE
    cycle_num = 0

    while True:
        cycle_num += 1
        cycle_total = 0

        for run_id in range(1, n + 1):
            final_state = graph.invoke(initial_state)
            count = final_state.get("persisted_count", 0)
            cycle_total += count
            print(f"Run {run_id}/{n}: persisted {count} URL(s) to data/collected_urls.db")

        print(f"Cycle {cycle_num} complete: {n} runs, {cycle_total} URL(s) persisted total")

        if not sys.stdin.isatty():
            print("Stdin is not a TTY; exiting after this cycle.")
            break

        try:
            answer = input("Continue with next cycle? [y/N]: ").strip().lower()
        except EOFError:
            answer = "n"

        if answer not in ("y", "yes"):
            break


if __name__ == "__main__":
    main()
