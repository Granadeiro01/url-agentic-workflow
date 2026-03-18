"""
src/inspection/task_config.py

Load and validate YAML task configs (docs/good_enough_spec.md § Task-specific rule format).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

KNOWN_FIELDS = {
    "name",
    "description",
    "n_min",
    "threshold",
    "required_keywords",
    "keyword_match",
    "allowed_years",
    "forbidden_years_only",
    "entity_terms",
    "blocklist",
    "domain_diversity_min",
}

DEFAULTS: dict[str, Any] = {
    "n_min": 5,
    "threshold": 3,
    "required_keywords": None,
    "keyword_match": "any",
    "allowed_years": None,
    "forbidden_years_only": False,
    "entity_terms": None,
    "blocklist": None,
    "domain_diversity_min": None,
}


def load_task_config(yaml_path: str | Path) -> dict[str, Any]:
    """
    Load a YAML task config file and return it with defaults applied.

    Args:
        yaml_path: Path to a .yaml task config file.

    Returns:
        Dict with all fields; missing optional fields filled with defaults.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If required fields are missing or unknown fields are present.
    """
    path = Path(yaml_path)
    if not path.exists():
        raise FileNotFoundError(f"Task config not found: {path}")

    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    validate_config(raw)

    config = {**DEFAULTS, **raw}
    return config


def validate_config(config: dict[str, Any]) -> None:
    """
    Validate a task config dict.

    Raises:
        ValueError: If required fields are missing or unknown fields are present.
    """
    if not config.get("name"):
        raise ValueError("Task config must have a 'name' field.")

    unknown = set(config.keys()) - KNOWN_FIELDS
    if unknown:
        raise ValueError(f"Unknown fields in task config: {sorted(unknown)}")

    keyword_match = config.get("keyword_match", "any")
    if keyword_match not in ("any", "all"):
        raise ValueError(f"keyword_match must be 'any' or 'all', got: {keyword_match!r}")

    n_min = config.get("n_min", DEFAULTS["n_min"])
    if not isinstance(n_min, int) or n_min < 1:
        raise ValueError(f"n_min must be a positive integer, got: {n_min!r}")

    threshold = config.get("threshold", DEFAULTS["threshold"])
    if not isinstance(threshold, int) or not (1 <= threshold <= 5):
        raise ValueError(f"threshold must be an integer between 1 and 5, got: {threshold!r}")
