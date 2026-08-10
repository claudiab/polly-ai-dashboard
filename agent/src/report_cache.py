"""Report cache keyed on (client_id, latest_test_id).

A client's report only changes when a new test lands (every 6-12 weeks), so
each key is generated at most once — the report agent's 5 LLM calls become a
one-time cost per test instead of a per-click cost. A new test produces a new
key, which is the whole invalidation story; re-seeding drops the table.
"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from . import db

_DDL = """
CREATE TABLE IF NOT EXISTS report_cache (
    client_id INTEGER NOT NULL,
    latest_test_id INTEGER NOT NULL,
    report_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (client_id, latest_test_id)
)
"""

_schema_ready: set[Path] = set()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db.DB_PATH)
    if db.DB_PATH not in _schema_ready:
        conn.execute(_DDL)
        _schema_ready.add(db.DB_PATH)
    return conn


def get_report(client_id: int, latest_test_id: int) -> dict | None:
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT report_json FROM report_cache WHERE client_id = ? AND latest_test_id = ?",
            (client_id, latest_test_id),
        ).fetchone()
    if row is None:
        return None
    try:
        return json.loads(row[0])
    except ValueError:  # corrupt row: treat as a miss so the report regenerates
        return None


def put_report(client_id: int, latest_test_id: int, report: dict) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT OR REPLACE INTO report_cache (client_id, latest_test_id, report_json, created_at)"
            " VALUES (?, ?, ?, ?)",
            (
                client_id,
                latest_test_id,
                json.dumps(report),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )
