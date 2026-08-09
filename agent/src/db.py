"""Read-only sqlite3 queries used by both the REST API and the agent."""

import sqlite3
from datetime import date
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "hydro.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _age(birthdate: str, on: date | None = None) -> int:
    b = date.fromisoformat(birthdate)
    on = on or date.today()
    return on.year - b.year - ((on.month, on.day) < (b.month, b.day))


def get_clients() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, first_name, last_name, sex, birthdate FROM clients ORDER BY last_name"
        ).fetchall()
    return [
        {**dict(r), "age": _age(r["birthdate"])} for r in rows
    ]


def get_client(client_id: int) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
    if row is None:
        return None
    return {**dict(row), "age": _age(row["birthdate"])}


def get_tests(client_id: int) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM tests WHERE client_id = ? ORDER BY test_date", (client_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_test(test_id: int) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM tests WHERE id = ?", (test_id,)).fetchone()
    return dict(row) if row else None


def get_norm_band(sex: str, age: int) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM norms WHERE sex = ? AND age_min <= ? AND age_max >= ?",
            (sex, age, age),
        ).fetchone()
    return dict(row) if row else None
