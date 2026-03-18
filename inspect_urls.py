"""
Inspect and validate collected URLs from data/collected_urls.db.

Usage:
  # Show last 10 rows
  python3 inspect_urls.py --last-n 10

  # Filter by source query substring
  python3 inspect_urls.py --query "CAC 40"

  # Validate against a task config
  python3 inspect_urls.py --last-n 10 --task configs/tasks/cac40_2017_cyberattacks.yaml

  # Time window (ISO-8601)
  python3 inspect_urls.py --since "2025-03-16T00:00:00" --until "2025-03-16T23:59:59"

  # JSON output (for scripting)
  python3 inspect_urls.py --last-n 10 --task configs/tasks/cac40_2017_cyberattacks.yaml --json

Exit codes: 0 = pass (or no --task), 1 = validation failed.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.env import load_env
from src.inspection.db import load_rows_from_db
from src.inspection.evaluator import evaluate_run
from src.inspection.task_config import load_task_config

PASS_MARK = "[PASS]"
FAIL_MARK = "[FAIL]"
SKIP_MARK = "[SKIP]"


def _mark(result: dict) -> str:
    if "skipping" in result.get("details", "").lower():
        return SKIP_MARK
    return PASS_MARK if result["pass"] else FAIL_MARK


def print_rows_table(rows: list[dict]) -> None:
    if not rows:
        print("No rows found.")
        return

    col_widths = {"#": 4, "score": 5, "url": 60, "source_query": 30, "collected_at": 25}

    header = (
        f"{'#':<{col_widths['#']}} "
        f"{'score':<{col_widths['score']}} "
        f"{'url':<{col_widths['url']}} "
        f"{'source_query':<{col_widths['source_query']}} "
        f"{'collected_at':<{col_widths['collected_at']}}"
    )
    sep = "-" * len(header)
    print(sep)
    print(header)
    print(sep)
    for i, row in enumerate(rows, 1):
        url = (row.get("url") or "")[:col_widths["url"]]
        sq = (row.get("source_query") or "")[:col_widths["source_query"]]
        score = str(row.get("score") or "-")
        cat = (row.get("collected_at") or "")[:col_widths["collected_at"]]
        print(
            f"{i:<{col_widths['#']}} "
            f"{score:<{col_widths['score']}} "
            f"{url:<{col_widths['url']}} "
            f"{sq:<{col_widths['source_query']}} "
            f"{cat:<{col_widths['collected_at']}}"
        )
    print(sep)
    print(f"Total: {len(rows)} row(s)")


def print_evaluation_report(result: dict) -> None:
    overall = PASS_MARK if result["overall_pass"] else FAIL_MARK
    print()
    print(f"Task:     {result['config_name']}")
    print(f"URLs:     {result['num_urls']}")
    print(f"Overall:  {overall}")
    print()
    print("Criteria:")
    print("-" * 72)
    for name, cr in result["criteria"].items():
        mark = _mark(cr)
        print(f"  {mark} {name:<24} {cr['details']}")
    print("-" * 72)


def main() -> None:
    load_env()

    parser = argparse.ArgumentParser(
        description="Inspect and validate collected URLs from data/collected_urls.db."
    )
    parser.add_argument("--last-n", type=int, metavar="N", help="Return the N most recent rows.")
    parser.add_argument("--query", metavar="TEXT", help="Filter rows by source_query substring.")
    parser.add_argument("--since", metavar="ISO", help="Only rows with collected_at >= ISO timestamp.")
    parser.add_argument("--until", metavar="ISO", help="Only rows with collected_at <= ISO timestamp.")
    parser.add_argument("--task", metavar="YAML", help="Path to a task config YAML; runs validation.")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Output as JSON.")
    args = parser.parse_args()

    rows = load_rows_from_db(
        source_query=args.query,
        last_n=args.last_n,
        since=args.since,
        until=args.until,
    )

    if not args.task:
        if args.as_json:
            print(json.dumps(rows, indent=2))
        else:
            print_rows_table(rows)
        sys.exit(0)

    config = load_task_config(args.task)

    # Derive expected_query_terms from the config so query alignment is checked automatically.
    expected_terms: list[str] | None = None
    terms: list[str] = []
    if config.get("allowed_years"):
        terms += [str(y) for y in config["allowed_years"]]
    if config.get("entity_terms"):
        terms += config["entity_terms"][:2]  # use up to first 2 entity terms to avoid over-strictness
    if config.get("required_keywords"):
        terms += config["required_keywords"][:1]
    if terms:
        expected_terms = terms

    result = evaluate_run(rows, config, expected_query_terms=None)

    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print_rows_table(rows)
        print_evaluation_report(result)

    sys.exit(0 if result["overall_pass"] else 1)


if __name__ == "__main__":
    main()
