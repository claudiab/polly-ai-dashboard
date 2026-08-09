"""The seeded data must be physically self-consistent: recomputing body fat %
from the raw weighing numbers (dry weight, underwater weight, residual volume,
water density) must reproduce the stored body fat %."""

import sqlite3

import pytest

from src.physics import bf_from_body_density, body_density_from_weighing, water_density
from src.seed import seed


@pytest.fixture(scope="module")
def rows(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("seed") / "hydro-test.db"
    seed(db_path)
    seed(db_path)  # deterministic; also proves reseeding works
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn.execute("SELECT * FROM tests").fetchall()
    finally:
        conn.close()


def test_seed_produces_all_clients_and_tests(rows):
    assert len(rows) == 62  # deterministic given random.seed(42)


def test_bf_roundtrip_within_rounding_error(rows):
    for r in rows:
        db_ = body_density_from_weighing(
            r["body_weight_kg"], r["underwater_weight_kg"],
            r["residual_volume_l"], r["water_density"],
        )
        assert bf_from_body_density(db_) == pytest.approx(r["body_fat_pct"], abs=0.1)


def test_stored_water_density_matches_temperature(rows):
    for r in rows:
        assert r["water_density"] == pytest.approx(water_density(r["water_temp_c"]), abs=1e-4)


def test_mass_components_sum(rows):
    for r in rows:
        assert r["fat_mass_kg"] + r["lean_mass_kg"] == pytest.approx(
            r["body_weight_kg"], abs=0.05
        )
