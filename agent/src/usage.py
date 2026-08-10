"""LLM usage metering: one usage_log row per model call.

Every chat model built by llm.get_chat_model carries a UsageCallback, so
metering happens at the only place tokens are actually spent. Attribution to a
client comes from a contextvar because the model call site never receives a
client id — the limits middleware sets it per-request, and the report agent
sets it per-section as a fallback for direct graph invocations (tests).
"""

import sqlite3
from contextlib import closing
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

from . import db

current_client_id: ContextVar[int | None] = ContextVar("current_client_id", default=None)

# Paths whose schema has been ensured this process — keeps DDL (and its SQLite
# write lock) off the per-call hot path while still working when tests point
# db.DB_PATH at a fresh temp file.
_schema_ready: set[Path] = set()

_DDL = """
CREATE TABLE IF NOT EXISTS usage_log (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    day TEXT NOT NULL,
    client_id INTEGER,
    feature TEXT NOT NULL,
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_usage_day_client ON usage_log (day, client_id);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db.DB_PATH)
    conn.row_factory = sqlite3.Row
    if db.DB_PATH not in _schema_ready:
        conn.executescript(_DDL)
        _schema_ready.add(db.DB_PATH)
    return conn


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def log_usage(
    feature: str,
    model: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    client_id: int | None = None,
) -> None:
    if client_id is None:
        client_id = current_client_id.get()
    now = datetime.now(timezone.utc)
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO usage_log (ts, day, client_id, feature, model, input_tokens, output_tokens)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                now.isoformat(timespec="seconds"),
                now.date().isoformat(),
                client_id,
                feature,
                model,
                int(input_tokens),
                int(output_tokens),
            ),
        )


def tokens_today(client_id: int | None) -> int:
    """Input+output tokens spent today (UTC) — the cap counter. None sums the
    unattributed bucket, so requests without a client id are still bounded."""
    if client_id is None:
        where, params = "client_id IS NULL", (_today(),)
    else:
        where, params = "client_id = ?", (_today(), client_id)
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(input_tokens + output_tokens), 0) FROM usage_log"
            f" WHERE day = ? AND {where}",
            params,
        ).fetchone()
    return int(row[0])


_SUMMARY_Q = (
    "SELECT {cols}COUNT(*) AS calls, COALESCE(SUM(input_tokens), 0) AS input_tokens,"
    " COALESCE(SUM(output_tokens), 0) AS output_tokens FROM usage_log WHERE day = ?{group}"
)


def summary(day: str | None = None) -> dict:
    day = day or _today()
    with closing(_connect()) as conn:
        totals = dict(conn.execute(_SUMMARY_Q.format(cols="", group=""), (day,)).fetchone())
        by_feature = [
            dict(r)
            for r in conn.execute(
                _SUMMARY_Q.format(cols="feature, ", group=" GROUP BY feature"), (day,)
            ).fetchall()
        ]
        by_client = [
            dict(r)
            for r in conn.execute(
                _SUMMARY_Q.format(cols="client_id, ", group=" GROUP BY client_id"), (day,)
            ).fetchall()
        ]
    return {"day": day, "totals": totals, "by_feature": by_feature, "by_client": by_client}


class UsageCallback(BaseCallbackHandler):
    """Writes one usage_log row per LLM call from the response's usage_metadata.

    The fake model has no usage_metadata — its calls are still counted (zeros),
    so call volume is visible even offline.
    """

    def __init__(self, feature: str, model: str):
        self.feature = feature
        self.model = model

    def on_llm_end(self, response, **kwargs) -> None:
        for generations in response.generations:
            for generation in generations:
                message = getattr(generation, "message", None)
                meta = getattr(message, "usage_metadata", None) or {}
                log_usage(
                    self.feature,
                    self.model,
                    meta.get("input_tokens", 0),
                    meta.get("output_tokens", 0),
                )
