"""Pure math for the goal planner and retest advisor (no LLM here)."""

import math
import statistics
from datetime import date, timedelta

from .report import DAYS_PER_MONTH, compute_trends

# Sustainable body-fat reduction rates, %-points per month.
MIN_RATE = 0.3
MAX_RATE = 1.0
DEFAULT_RATE = 0.5
# Beyond this horizon a plan is flagged infeasible — and milestone enumeration
# stops there too, so an absurd target can't allocate an unbounded list.
MAX_FEASIBLE_MONTHS = 24


def plan_goal(tests: list[dict], target_bf_pct: float) -> dict:
    """Milestone schedule toward a target body-fat %, paced by the client's
    own observed rate when it's realistic, else a sustainable default."""
    current = tests[-1]["body_fat_pct"]
    last_date = date.fromisoformat(tests[-1]["test_date"])

    if target_bf_pct >= current:
        return {
            "current_bf_pct": current,
            "target_bf_pct": target_bf_pct,
            "already_achieved": True,
            "note": "You're already at or below this target — consider a maintenance "
            "or lean-mass goal instead.",
            "milestones": [],
        }

    observed = compute_trends(tests)["body_fat_pct"]["slope_per_month"]
    # A negative observed slope means they're already losing; pace the plan on
    # that rate clamped to a sustainable band.
    rate = min(max(-observed, MIN_RATE), MAX_RATE) if observed < 0 else DEFAULT_RATE

    months = math.ceil((current - target_bf_pct) / rate)
    milestones = []
    for m in range(1, min(months, MAX_FEASIBLE_MONTHS) + 1):
        milestones.append(
            {
                "date": (last_date + timedelta(days=round(DAYS_PER_MONTH * m))).isoformat(),
                "target_bf_pct": round(max(current - rate * m, target_bf_pct), 1),
            }
        )

    return {
        "current_bf_pct": current,
        "target_bf_pct": target_bf_pct,
        "already_achieved": False,
        "monthly_rate_pct": round(rate, 2),
        "months": months,
        "feasible": months <= MAX_FEASIBLE_MONTHS,
        "note": (
            "Paced on your own recent rate of change."
            if observed < 0
            else "Paced on a sustainable default rate, since your recent trend isn't downward."
        ),
        "milestones": milestones,
    }


def retest_recommendation(tests: list[dict]) -> dict:
    """When to schedule the next hydrostatic test, from cadence + progress rate."""
    last_date = date.fromisoformat(tests[-1]["test_date"])
    gaps = [
        (
            date.fromisoformat(tests[i]["test_date"])
            - date.fromisoformat(tests[i - 1]["test_date"])
        ).days
        for i in range(1, len(tests))
    ]
    median_gap = statistics.median(gaps) if gaps else None

    slope = compute_trends(tests)["body_fat_pct"]["slope_per_month"] if len(tests) > 1 else 0.0
    rate = abs(slope)
    if rate >= 0.3:
        weeks, why = 6, "your body composition is changing quickly, so shorter intervals catch real change"
    elif rate >= 0.1:
        weeks, why = 8, "you're progressing steadily; 8 weeks gives changes time to exceed measurement noise"
    else:
        weeks, why = 12, "your numbers are stable, so a longer interval avoids retesting noise"

    return {
        "last_test_date": last_date.isoformat(),
        "median_cadence_days": median_gap,
        "progress_rate_pct_per_month": round(slope, 2),
        "recommended_interval_weeks": weeks,
        "recommended_date": (last_date + timedelta(weeks=weeks)).isoformat(),
        "rationale": why,
    }
