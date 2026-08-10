from src.goals import DEFAULT_RATE, MAX_RATE, plan_goal, retest_recommendation


def make_history(bfs: list[float], start_month: int = 1) -> list[dict]:
    tests = []
    for i, bf in enumerate(bfs):
        weight = 70.0
        tests.append(
            {
                "test_date": f"2026-{start_month + i:02d}-01",
                "body_fat_pct": bf,
                "body_weight_kg": weight,
                "fat_mass_kg": weight * bf / 100,
                "lean_mass_kg": weight * (1 - bf / 100),
            }
        )
    return tests


def test_plan_goal_paces_on_observed_rate():
    # Losing ~1 pt/month -> rate clamps into [0.3, 1.0], plan reaches target.
    plan = plan_goal(make_history([28.0, 27.0, 26.0]), 24.0)
    assert not plan["already_achieved"]
    assert 0.3 <= plan["monthly_rate_pct"] <= MAX_RATE
    assert plan["milestones"][-1]["target_bf_pct"] == 24.0
    assert plan["months"] == len(plan["milestones"])
    assert plan["feasible"]


def test_plan_goal_regressing_client_uses_default_rate():
    plan = plan_goal(make_history([24.0, 25.0, 26.0]), 24.0)
    assert plan["monthly_rate_pct"] == DEFAULT_RATE
    assert "sustainable default" in plan["note"]


def test_plan_goal_already_achieved():
    plan = plan_goal(make_history([20.0, 19.0]), 21.0)
    assert plan["already_achieved"]
    assert plan["milestones"] == []


def test_plan_goal_far_target_flagged_infeasible():
    plan = plan_goal(make_history([40.0, 39.9]), 10.0)
    assert plan["months"] > 24
    assert not plan["feasible"]


def test_milestones_monotonic_and_bounded():
    plan = plan_goal(make_history([30.0, 29.0, 28.0]), 25.0)
    targets = [m["target_bf_pct"] for m in plan["milestones"]]
    assert targets == sorted(targets, reverse=True)
    assert all(t >= 25.0 for t in targets)


def test_retest_fast_progress_short_interval():
    rec = retest_recommendation(make_history([30.0, 29.0, 28.0]))
    assert rec["recommended_interval_weeks"] == 6
    assert rec["last_test_date"] == "2026-03-01"


def test_retest_plateau_long_interval():
    rec = retest_recommendation(make_history([25.0, 25.0, 25.0]))
    assert rec["recommended_interval_weeks"] == 12
    assert rec["progress_rate_pct_per_month"] == 0.0


def test_plan_goal_milestones_capped_for_infeasible_target():
    # An absurd target must not enumerate an unbounded milestone list.
    plan = plan_goal(make_history([40.0, 39.9]), 10.0)
    assert not plan["feasible"]
    assert len(plan["milestones"]) == 24


def test_retest_median_of_even_gap_count():
    # Gaps for months 1-5 are [31, 28, 31, 30] days -> true median 30.5
    # (the old upper-middle-element shortcut returned 31).
    rec = retest_recommendation(make_history([30.0, 29.0, 28.0, 27.5, 27.0]))
    assert rec["median_cadence_days"] == 30.5


def test_retest_single_test_defaults_to_plateau_interval():
    rec = retest_recommendation(make_history([25.0]))
    assert rec["median_cadence_days"] is None
    assert rec["recommended_interval_weeks"] == 12
