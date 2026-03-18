"""
src/inspection/evaluator.py

Orchestrate all criterion checks into a single evaluation report.
"""

from __future__ import annotations

from typing import Any

from src.inspection.criteria import (
    check_blocklist,
    check_domain_diversity,
    check_entity_terms,
    check_keywords,
    check_minimum_yield,
    check_no_duplicates,
    check_query_alignment,
    check_temporal_fit,
    check_threshold_respected,
)


def evaluate_run(
    rows: list[dict[str, Any]],
    config: dict[str, Any],
    expected_query_terms: list[str] | None = None,
) -> dict[str, Any]:
    """
    Evaluate a set of DB rows against a task config and return a full results dict.

    Args:
        rows:                 List of row dicts from load_rows_from_db().
        config:               Task config dict (from load_task_config()).
        expected_query_terms: Terms that must appear in source_query (e.g. ["CAC 40", "2017"]).
                              If None, query alignment check is skipped.

    Returns:
        Dict with:
          config_name   – name from config
          num_urls      – len(rows)
          criteria      – dict of criterion name → result dict {"pass", "details", ...}
          overall_pass  – True iff all criteria pass
    """
    criteria: dict[str, dict[str, Any]] = {}

    criteria["threshold_respected"] = check_threshold_respected(
        rows, config["threshold"]
    )
    criteria["minimum_yield"] = check_minimum_yield(rows, config["n_min"])
    criteria["keywords"] = check_keywords(
        rows,
        config.get("required_keywords"),
        config.get("keyword_match", "any"),
    )
    criteria["temporal_fit"] = check_temporal_fit(
        rows,
        config.get("allowed_years"),
        config.get("forbidden_years_only", False),
    )
    criteria["entity_terms"] = check_entity_terms(
        rows, config.get("entity_terms")
    )
    criteria["no_duplicates"] = check_no_duplicates(rows)
    criteria["query_alignment"] = check_query_alignment(rows, expected_query_terms)
    criteria["blocklist"] = check_blocklist(rows, config.get("blocklist"))
    criteria["domain_diversity"] = check_domain_diversity(
        rows, config.get("domain_diversity_min")
    )

    overall_pass = all(c["pass"] for c in criteria.values())

    return {
        "config_name": config.get("name", "(unnamed)"),
        "num_urls": len(rows),
        "criteria": criteria,
        "overall_pass": overall_pass,
    }
