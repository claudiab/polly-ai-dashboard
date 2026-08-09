"""Shared fixtures. DB-touching tests run against a seeded TEMP database —
never the developer's real hydro.db (reseeding would wipe report_cache rows,
each worth 5 LLM calls, and pollute usage metering)."""

import pytest

from src import db
from src.seed import seed


@pytest.fixture()
def seeded_tmp_db(tmp_path, monkeypatch):
    path = tmp_path / "hydro-test.db"
    seed(path)
    monkeypatch.setattr(db, "DB_PATH", path)
    return path
