"""
src/inspection/criteria.py

Individual good-enough criterion check functions (docs/good_enough_spec.md).
Each function takes a list of row dicts and returns a result dict:
  {"pass": bool, "details": str, "per_url": [...]}  (per_url omitted for non-per-URL checks)
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse


def _text_for_row(row: dict[str, Any]) -> str:
    """Combine snippet-like fields into one searchable string (lowercase)."""
    snippet = row.get("snippet") or row.get("reason") or ""
    url = row.get("url") or ""
    return f"{snippet} {url}".lower()


def check_threshold_respected(
    rows: list[dict[str, Any]], threshold: int
) -> dict[str, Any]:
    """
    Criterion 1: Every row with a non-NULL score has score >= threshold.
    Rows without scores (--no-evaluate runs) are skipped.
    """
    scored = [r for r in rows if r.get("score") is not None]
    if not scored:
        return {"pass": True, "details": "No scored rows (evaluator was not used); skipping."}

    failing = [r for r in scored if r["score"] < threshold]
    passed = len(failing) == 0
    details = (
        f"All {len(scored)} scored rows have score >= {threshold}."
        if passed
        else f"{len(failing)}/{len(scored)} rows have score < {threshold}."
    )
    return {
        "pass": passed,
        "details": details,
        "per_url": [
            {"url": r["url"], "score": r["score"], "pass": r["score"] >= threshold}
            for r in scored
        ],
    }


def check_minimum_yield(rows: list[dict[str, Any]], n_min: int) -> dict[str, Any]:
    """Criterion 2: At least n_min URLs were persisted."""
    count = len(rows)
    passed = count >= n_min
    return {
        "pass": passed,
        "details": f"{count} URL(s) persisted; required >= {n_min}.",
    }


def check_keywords(
    rows: list[dict[str, Any]],
    required_keywords: list[str] | None,
    keyword_match: str = "any",
) -> dict[str, Any]:
    """
    Criterion 3: Each URL's snippet/URL matches required keywords.
    keyword_match='any': at least one keyword must be present per URL.
    keyword_match='all': all keywords must be present per URL.
    Returns True if required_keywords is None or empty.
    """
    if not required_keywords:
        return {"pass": True, "details": "No required keywords; skipping."}

    kw_lower = [k.lower() for k in required_keywords]
    per_url = []
    for row in rows:
        text = _text_for_row(row)
        matched = [kw for kw in kw_lower if kw in text]
        if keyword_match == "all":
            row_pass = len(matched) == len(kw_lower)
        else:
            row_pass = len(matched) > 0
        per_url.append({"url": row.get("url"), "matched_keywords": matched, "pass": row_pass})

    failing = [r for r in per_url if not r["pass"]]
    passed = len(failing) == 0
    details = (
        f"{len(rows)}/{len(rows)} URLs match keywords ({keyword_match})."
        if passed
        else f"{len(failing)}/{len(rows)} URLs do not match keywords ({keyword_match})."
    )
    return {"pass": passed, "details": details, "per_url": per_url}


def check_temporal_fit(
    rows: list[dict[str, Any]],
    allowed_years: list[int] | None,
    forbidden_years_only: bool = False,
) -> dict[str, Any]:
    """
    Criterion 4: Snippet/URL contains at least one allowed year.
    If forbidden_years_only=True, also fail rows where the snippet contains
    only years NOT in allowed_years and no allowed year.
    Returns True if allowed_years is None or empty.
    """
    if not allowed_years:
        return {"pass": True, "details": "No year constraints; skipping."}

    allowed_strs = {str(y) for y in allowed_years}
    year_pattern = re.compile(r"\b(19|20)\d{2}\b")

    per_url = []
    for row in rows:
        text = _text_for_row(row)
        found_years = set(year_pattern.findall(text))
        # year_pattern captures only first two digits; rebuild full years
        all_years_in_text = {m for m in re.findall(r"\b((?:19|20)\d{2})\b", text)}
        has_allowed = bool(all_years_in_text & allowed_strs)
        only_forbidden = (
            forbidden_years_only
            and bool(all_years_in_text)
            and not has_allowed
        )
        row_pass = has_allowed and not only_forbidden
        per_url.append({
            "url": row.get("url"),
            "years_found": sorted(all_years_in_text),
            "pass": row_pass,
        })

    failing = [r for r in per_url if not r["pass"]]
    passed = len(failing) == 0
    details = (
        f"{len(rows)}/{len(rows)} URLs contain allowed year(s) {allowed_years}."
        if passed
        else f"{len(failing)}/{len(rows)} URLs missing allowed year(s) {allowed_years}."
    )
    return {"pass": passed, "details": details, "per_url": per_url}


def check_entity_terms(
    rows: list[dict[str, Any]],
    entity_terms: list[str] | None,
) -> dict[str, Any]:
    """
    Criterion (task-specific): Snippet/URL contains at least one entity term.
    Returns True if entity_terms is None or empty.
    """
    if not entity_terms:
        return {"pass": True, "details": "No entity terms defined; skipping."}

    terms_lower = [t.lower() for t in entity_terms]
    per_url = []
    for row in rows:
        text = _text_for_row(row)
        matched = [t for t in terms_lower if t in text]
        row_pass = len(matched) > 0
        per_url.append({"url": row.get("url"), "matched_entities": matched, "pass": row_pass})

    failing = [r for r in per_url if not r["pass"]]
    passed = len(failing) == 0
    details = (
        f"{len(rows)}/{len(rows)} URLs match entity terms."
        if passed
        else f"{len(failing)}/{len(rows)} URLs do not match any entity term."
    )
    return {"pass": passed, "details": details, "per_url": per_url}


def check_no_duplicates(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Criterion 5: No duplicate URLs within the loaded set of rows."""
    urls = [r.get("url") for r in rows]
    distinct = len(set(u for u in urls if u))
    total = len(urls)
    passed = distinct == total
    details = (
        f"{total} distinct URLs (no duplicates)."
        if passed
        else f"{total - distinct} duplicate URL(s) found in {total} rows."
    )
    return {"pass": passed, "details": details}


def check_query_alignment(
    rows: list[dict[str, Any]],
    expected_query_terms: list[str] | None,
) -> dict[str, Any]:
    """
    Criterion 6: source_query for all rows contains the required constraint terms.
    Returns True if expected_query_terms is None or empty.
    """
    if not expected_query_terms:
        return {"pass": True, "details": "No expected query terms; skipping."}

    terms_lower = [t.lower() for t in expected_query_terms]
    per_row = []
    for row in rows:
        sq = (row.get("source_query") or "").lower()
        missing = [t for t in terms_lower if t not in sq]
        per_row.append({"url": row.get("url"), "source_query": row.get("source_query"), "missing_terms": missing, "pass": len(missing) == 0})

    failing = [r for r in per_row if not r["pass"]]
    passed = len(failing) == 0
    details = (
        f"All rows' source_query contains required terms {expected_query_terms}."
        if passed
        else f"{len(failing)}/{len(rows)} rows' source_query missing required terms."
    )
    return {"pass": passed, "details": details, "per_url": per_row}


def check_blocklist(
    rows: list[dict[str, Any]],
    blocklist: list[str] | None,
) -> dict[str, Any]:
    """
    Optional criterion: Snippet/URL must not contain any blocked term.
    Returns True if blocklist is None or empty.
    """
    if not blocklist:
        return {"pass": True, "details": "No blocklist defined; skipping."}

    blocked_lower = [b.lower() for b in blocklist]
    per_url = []
    for row in rows:
        text = _text_for_row(row)
        found = [b for b in blocked_lower if b in text]
        row_pass = len(found) == 0
        per_url.append({"url": row.get("url"), "blocked_terms_found": found, "pass": row_pass})

    failing = [r for r in per_url if not r["pass"]]
    passed = len(failing) == 0
    details = (
        "No blocked terms found in any URL."
        if passed
        else f"{len(failing)}/{len(rows)} URLs contain blocked terms."
    )
    return {"pass": passed, "details": details, "per_url": per_url}


def check_domain_diversity(
    rows: list[dict[str, Any]],
    min_count: int | None,
) -> dict[str, Any]:
    """
    Optional criterion: At least min_count distinct hostnames in persisted URLs.
    Returns True if min_count is None.
    """
    if min_count is None:
        return {"pass": True, "details": "No domain diversity requirement; skipping."}

    hostnames: set[str] = set()
    for row in rows:
        url = row.get("url") or ""
        try:
            host = urlparse(url).hostname or ""
            if host:
                hostnames.add(host)
        except Exception:
            pass

    count = len(hostnames)
    passed = count >= min_count
    details = (
        f"{count} distinct domain(s) >= {min_count}."
        if passed
        else f"Only {count} distinct domain(s); required >= {min_count}."
    )
    return {"pass": passed, "details": details, "domains": sorted(hostnames)}
