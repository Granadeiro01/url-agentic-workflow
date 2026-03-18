"""
URL store for the URL workflow: append URLs to a SQLite DB in data/.

Used only by the URL workflow graph; not registered in get_tools().
"""

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = "data/collected_urls.db"
TABLE_NAME = "collected_urls"


def _db_path() -> Path:
    """Path to the SQLite file; create data/ if missing."""
    raw = os.environ.get("URL_WORKFLOW_DB_PATH", DEFAULT_DB_PATH).strip()
    path = Path(raw)
    if not path.is_absolute():
        # Repo root = parent of src/
        repo_root = Path(__file__).resolve().parent.parent.parent
        path = repo_root / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def append_to_database(
    url: str,
    score: int | None,
    reason: str | None,
    source_query: str,
) -> None:
    """Append one URL to the SQLite store. Duplicate URLs are ignored."""
    path = _db_path()
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                score INTEGER,
                reason TEXT,
                source_query TEXT,
                collected_at TEXT NOT NULL
            )
            """
        )
        collected_at = datetime.now(timezone.utc).isoformat()
        conn.execute(
            f"""
            INSERT OR IGNORE INTO {TABLE_NAME} (url, score, reason, source_query, collected_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (url, score, reason, source_query, collected_at),
        )
        conn.commit()
    finally:
        conn.close()
