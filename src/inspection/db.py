"""
src/inspection/db.py

Load rows from the SQLite URL store (data/collected_urls.db).
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = "data/collected_urls.db"
TABLE_NAME = "collected_urls"


def _resolve_db_path() -> Path:
    """Resolve the DB path, relative to repo root if not absolute."""
    raw = os.environ.get("URL_WORKFLOW_DB_PATH", DEFAULT_DB_PATH).strip()
    path = Path(raw)
    if not path.is_absolute():
        repo_root = Path(__file__).resolve().parent.parent.parent
        path = repo_root / path
    return path


def load_rows_from_db(
    db_path: str | Path | None = None,
    source_query: str | None = None,
    last_n: int | None = None,
    since: str | None = None,
    until: str | None = None,
) -> list[dict[str, Any]]:
    """
    Load rows from the collected_urls table.

    Args:
        db_path:      Path to the SQLite file; defaults to URL_WORKFLOW_DB_PATH env or data/collected_urls.db.
        source_query: If set, only return rows whose source_query contains this string (case-insensitive).
        last_n:       If set, return only the N most recent rows (by id / collected_at).
        since:        ISO-8601 timestamp; only return rows with collected_at >= since.
        until:        ISO-8601 timestamp; only return rows with collected_at <= until.

    Returns:
        List of row dicts with keys: id, url, score, reason, source_query, collected_at.
        Empty list if the DB or table does not exist yet.
    """
    path = Path(db_path) if db_path else _resolve_db_path()
    if not path.exists():
        return []

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (TABLE_NAME,),
        )
        if cursor.fetchone() is None:
            return []

        conditions: list[str] = []
        params: list[Any] = []

        if source_query:
            conditions.append("LOWER(source_query) LIKE ?")
            params.append(f"%{source_query.lower()}%")
        if since:
            conditions.append("collected_at >= ?")
            params.append(since)
        if until:
            conditions.append("collected_at <= ?")
            params.append(until)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        order = "ORDER BY id DESC"
        limit = f"LIMIT {int(last_n)}" if last_n else ""

        sql = f"SELECT * FROM {TABLE_NAME} {where} {order} {limit}".strip()
        cursor.execute(sql, params)
        rows = [dict(row) for row in cursor.fetchall()]
        # Return in ascending order (oldest first) so output is natural
        rows.reverse()
        return rows
    finally:
        conn.close()


def get_distinct_urls(rows: list[dict[str, Any]]) -> list[str]:
    """Return deduplicated list of URLs from a set of rows, preserving order."""
    seen: set[str] = set()
    result: list[str] = []
    for row in rows:
        url = row.get("url", "")
        if url and url not in seen:
            seen.add(url)
            result.append(url)
    return result
