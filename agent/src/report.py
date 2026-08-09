"""Pure trend math + norms comparison for the progress report (no LLM here)."""

from datetime import date

from .norms import classify

METRICS = ["body_fat_pct", "lean_mass_kg", "fat_mass_kg", "body_weight_kg"]
DAYS_PER_MONTH = 30.44  # shared with goals.py so milestone dates match slope pacing


def _slope_per_month(points: list[tuple[float, float]]) -> float:
    """Least-squares slope for (days, value) points, scaled to per-30.44-days."""
    n = len(points)
    if n < 2:
        return 0.0
    mean_x = sum(p[0] for p in points) / n
    mean_y = sum(p[1] for p in points) / n
    denom = sum((p[0] - mean_x) ** 2 for p in points)
    if denom == 0:
        return 0.0
    slope_per_day = sum((p[0] - mean_x) * (p[1] - mean_y) for p in points) / denom
    return slope_per_day * DAYS_PER_MONTH


def compute_trends(tests: list[dict]) -> dict:
    """Per-metric first/last/delta and monthly slope across the test history."""
    if not tests:
        return {}
    t0 = date.fromisoformat(tests[0]["test_date"])
    trends: dict = {
        "n_tests": len(tests),
        "first_date": tests[0]["test_date"],
        "last_date": tests[-1]["test_date"],
        "span_days": (date.fromisoformat(tests[-1]["test_date"]) - t0).days,
    }
    for metric in METRICS:
        points = [
            ((date.fromisoformat(t["test_date"]) - t0).days, t[metric]) for t in tests
        ]
        first, last = tests[0][metric], tests[-1][metric]
        trends[metric] = {
            "first": first,
            "last": last,
            "delta": round(last - first, 2),
            "slope_per_month": round(_slope_per_month(points), 3),
        }
    return trends


def compare_norms(latest_body_fat_pct: float, norm_band: dict | None) -> dict:
    """Where the client's latest BF% sits within their age/sex norm band."""
    if norm_band is None:
        return {}
    category = classify(latest_body_fat_pct, norm_band)
    return {
        "latest_body_fat_pct": latest_body_fat_pct,
        "category": category,
        "band": norm_band,
        "distance_to_next_better_pct": _distance_to_next_better(latest_body_fat_pct, norm_band),
    }


def _distance_to_next_better(bf: float, band: dict) -> float | None:
    thresholds = [band["excellent_max"], band["good_max"], band["average_max"], band["poor_max"]]
    better = [t for t in thresholds if t < bf]
    if not better:
        return None  # already in the best category
    return round(bf - max(better), 1)
