import json

import pytest

from src import db
from src.tools import (
    create_goal_plan,
    recommend_retest,
    show_measurement_breakdown,
    show_test_card,
)


def test_tools_degrade_gracefully_on_unknown_ids():
    assert show_test_card.invoke({"test_id": 999999}) == "Test 999999 not found."
    assert show_measurement_breakdown.invoke({"test_id": 999999}) == "Test 999999 not found."
    assert (
        create_goal_plan.invoke({"client_id": 999999, "target_bf_pct": 20.0})
        == "No test history found for that client."
    )
    assert recommend_retest.invoke({"client_id": 999999}) == "No test history found for that client."


def test_measurement_breakdown_matches_stored_test():
    # Runs against the real seeded hydro.db (same convention as test_report_cache).
    tests = db.get_tests(1)
    assert tests, "seeded db expected (run: uv run python -m src.seed)"
    t = tests[-1]
    out = json.loads(show_measurement_breakdown.invoke({"test_id": t["id"]}))
    assert out["body_fat_pct"] == pytest.approx(t["body_fat_pct"], abs=0.1)
    assert out["dry_weight_kg"] == t["body_weight_kg"]
    assert out["body_volume_l"] > 0
