"""Body-fat percentage norm bands by sex and age (ACE/Cooper-style categories).

A reading at or below `excellent_max` is "excellent", between `excellent_max`
and `good_max` is "good", and so on. Above `poor_max` is "at risk".
"""

NORM_BANDS: list[tuple[str, int, int, float, float, float, float]] = [
    # (sex, age_min, age_max, excellent_max, good_max, average_max, poor_max)
    ("M", 18, 29, 10.5, 14.8, 18.6, 23.1),
    ("M", 30, 39, 14.5, 18.2, 21.3, 24.9),
    ("M", 40, 49, 17.4, 20.6, 23.4, 27.1),
    ("M", 50, 59, 19.1, 22.1, 24.6, 28.1),
    ("M", 60, 79, 19.7, 22.6, 25.2, 28.5),
    ("F", 18, 29, 16.5, 19.4, 22.7, 27.1),
    ("F", 30, 39, 17.4, 21.0, 24.4, 29.1),
    ("F", 40, 49, 19.8, 23.6, 27.1, 31.9),
    ("F", 50, 59, 22.5, 26.6, 30.1, 34.5),
    ("F", 60, 79, 23.2, 27.1, 30.8, 35.4),
]

CATEGORIES = ["excellent", "good", "average", "below average", "at risk"]


def classify(body_fat_pct: float, band: dict) -> str:
    if body_fat_pct <= band["excellent_max"]:
        return "excellent"
    if body_fat_pct <= band["good_max"]:
        return "good"
    if body_fat_pct <= band["average_max"]:
        return "average"
    if body_fat_pct <= band["poor_max"]:
        return "below average"
    return "at risk"
