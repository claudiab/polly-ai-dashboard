from src.norms import NORM_BANDS, classify
from src.report import compare_norms, compute_trends


def band(sex: str, age: int) -> dict:
    for s, lo, hi, e, g, a, p in NORM_BANDS:
        if s == sex and lo <= age <= hi:
            return {
                "sex": s, "age_min": lo, "age_max": hi,
                "excellent_max": e, "good_max": g, "average_max": a, "poor_max": p,
            }
    raise AssertionError("no band")


def make_test(test_date: str, bf: float, weight: float) -> dict:
    fat = weight * bf / 100
    return {
        "test_date": test_date,
        "body_fat_pct": bf,
        "body_weight_kg": weight,
        "fat_mass_kg": fat,
        "lean_mass_kg": weight - fat,
    }


def test_compute_trends_delta_and_slope_sign():
    tests = [
        make_test("2026-01-01", 30.0, 80.0),
        make_test("2026-02-01", 28.0, 79.0),
        make_test("2026-03-01", 26.0, 78.0),
    ]
    trends = compute_trends(tests)
    assert trends["n_tests"] == 3
    assert trends["body_fat_pct"]["delta"] == -4.0
    assert trends["body_fat_pct"]["slope_per_month"] < 0
    assert trends["span_days"] == 59


def test_compute_trends_empty_and_single():
    assert compute_trends([]) == {}
    trends = compute_trends([make_test("2026-01-01", 25.0, 70.0)])
    assert trends["body_fat_pct"]["slope_per_month"] == 0.0
    assert trends["body_fat_pct"]["delta"] == 0.0


def test_classify_covers_all_categories():
    b = band("M", 30)
    assert classify(10.0, b) == "excellent"
    assert classify(15.0, b) == "good"
    assert classify(20.0, b) == "average"
    assert classify(23.0, b) == "below average"
    assert classify(30.0, b) == "at risk"


def test_compare_norms_distance():
    b = band("F", 28)  # excellent<=16.5 good<=19.4 average<=22.7 poor<=27.1
    result = compare_norms(21.0, b)
    assert result["category"] == "average"
    assert result["distance_to_next_better_pct"] == 1.6  # 21.0 - 19.4
    # already excellent -> no better category
    assert compare_norms(15.0, b)["distance_to_next_better_pct"] is None
    # missing band degrades gracefully
    assert compare_norms(20.0, None) == {}
