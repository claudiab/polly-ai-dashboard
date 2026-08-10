import json

import pytest

from src import db
from src.tools import (
    create_goal_plan,
    recommend_retest,
    show_measurement_breakdown,
    show_test_card,
)


def test_tools_degrade_gracefully_on_unknown_ids(seeded_tmp_db):
    assert show_test_card.invoke({"test_id": 999999}) == "Test 999999 not found."
    assert show_measurement_breakdown.invoke({"test_id": 999999}) == "Test 999999 not found."
    assert (
        create_goal_plan.invoke({"client_id": 999999, "target_bf_pct": 20.0})
        == "No test history found for that client."
    )
    assert recommend_retest.invoke({"client_id": 999999}) == "No test history found for that client."


def test_measurement_breakdown_matches_stored_test(seeded_tmp_db):
    tests = db.get_tests(1)
    t = tests[-1]
    out = json.loads(show_measurement_breakdown.invoke({"test_id": t["id"]}))
    assert out["body_fat_pct"] == pytest.approx(t["body_fat_pct"], abs=0.1)
    assert out["dry_weight_kg"] == t["body_weight_kg"]
    assert out["body_volume_l"] > 0


def test_tools_scoped_to_attributed_client(seeded_tmp_db):
    # When the request is attributed (cap middleware contextvar), a hallucinated
    # id for a DIFFERENT client is refused instead of leaking their data.
    from src import usage

    other_clients_test = db.get_tests(1)[-1]["id"]
    token = usage.current_client_id.set(2)
    try:
        assert (
            show_test_card.invoke({"test_id": other_clients_test})
            == "That test isn't in this client's history."
        )
        assert "different client" in create_goal_plan.invoke(
            {"client_id": 1, "target_bf_pct": 20.0}
        )
        assert "different client" in recommend_retest.invoke({"client_id": 1})
    finally:
        usage.current_client_id.reset(token)


def test_goal_target_validated(seeded_tmp_db):
    out = create_goal_plan.invoke({"client_id": 1, "target_bf_pct": -1000000.0})
    assert "isn't a realistic goal" in out
    out = create_goal_plan.invoke({"client_id": 1, "target_bf_pct": 95.0})
    assert "isn't a realistic goal" in out


def test_sparkline_metric_validated():
    from src.tools import show_trend_mini_chart

    out = show_trend_mini_chart.invoke({"metric": "voodoo_metric"})
    assert out.startswith("Unknown metric")
