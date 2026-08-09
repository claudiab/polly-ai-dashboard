"""Deterministic mock-data seeder: 10 clients, 4-8 hydrostatic tests each.

Each client follows a body-fat trajectory archetype (improver / plateau /
regresser / yo-yo). Underwater weight is back-computed from the target BF%
via the Siri + hydrostatic equations, so recomputing BF% from the raw
weighing numbers reproduces the stored value — the mock data is physically
consistent and the copilot's physics explanations check out.

Run: uv run python -m src.seed
"""

import math
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from .norms import NORM_BANDS
from .physics import body_density_from_bf, underwater_weight, water_density

DB_PATH = Path(__file__).resolve().parent.parent / "hydro.db"

SCHEMA = """
DROP TABLE IF EXISTS tests;
DROP TABLE IF EXISTS clients;
DROP TABLE IF EXISTS norms;
-- Cached reports are keyed on test ids, so a reseed invalidates them all.
DROP TABLE IF EXISTS report_cache;

CREATE TABLE clients (
    id INTEGER PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    sex TEXT NOT NULL CHECK (sex IN ('M', 'F')),
    birthdate DATE NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE tests (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id),
    test_date DATE NOT NULL,
    body_weight_kg REAL NOT NULL,
    underwater_weight_kg REAL NOT NULL,
    residual_volume_l REAL NOT NULL,
    water_temp_c REAL NOT NULL,
    water_density REAL NOT NULL,
    body_density REAL NOT NULL,
    body_fat_pct REAL NOT NULL,
    fat_mass_kg REAL NOT NULL,
    lean_mass_kg REAL NOT NULL,
    notes TEXT
);

CREATE TABLE norms (
    sex TEXT NOT NULL,
    age_min INTEGER NOT NULL,
    age_max INTEGER NOT NULL,
    excellent_max REAL NOT NULL,
    good_max REAL NOT NULL,
    average_max REAL NOT NULL,
    poor_max REAL NOT NULL
);
"""

CLIENTS = [
    # (first, last, sex, birthdate, archetype, start_bf%, start_weight_kg, n_tests)
    ("Maya", "Torres", "F", "1998-03-14", "improver", 31.0, 74.0, 7),
    ("Derek", "Chen", "M", "1990-07-02", "improver", 26.5, 96.0, 8),
    ("Sofia", "Alvarez", "F", "1985-11-20", "plateau", 24.5, 63.0, 6),
    ("James", "Whitfield", "M", "1978-01-09", "regresser", 18.0, 82.0, 5),
    ("Priya", "Natarajan", "F", "1993-06-30", "yo-yo", 27.0, 68.0, 8),
    ("Tom", "Okafor", "M", "2001-09-17", "improver", 21.0, 88.0, 6),
    ("Linda", "Marsh", "F", "1969-04-25", "plateau", 33.0, 78.0, 5),
    ("Carlos", "Reyes", "M", "1983-12-05", "yo-yo", 23.0, 90.0, 7),
    ("Emma", "Lindqvist", "F", "1996-08-11", "regresser", 21.5, 60.0, 4),
    ("Frank", "DiStefano", "M", "1964-02-28", "improver", 28.0, 94.0, 6),
]

NOTE_POOL = [
    None, None, None,
    "Great trial - full exhale on second attempt.",
    "Client reported new strength program since last visit.",
    "Slight difficulty exhaling fully; best of three trials used.",
    "Tested earlier in the day than usual.",
    "Client fasted 3h before test as recommended.",
]


def bf_trajectory(archetype: str, start_bf: float, i: int, n: int, rng: random.Random) -> float:
    """Target BF% for test i of n (0-indexed), before per-test noise."""
    t = i / max(n - 1, 1)
    if archetype == "improver":
        drop = start_bf * 0.22          # lose ~22% of starting BF% over the span
        target = start_bf - drop * t
    elif archetype == "plateau":
        target = start_bf - 0.8 * t     # nearly flat
    elif archetype == "regresser":
        target = start_bf + 3.5 * t
    else:  # yo-yo
        target = start_bf - 2.5 * math.sin(2 * math.pi * t * 1.5)
    return max(6.0, target + rng.uniform(-0.5, 0.5))


def seed(db_path: Path = DB_PATH) -> None:
    rng = random.Random(42)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)

    conn.executemany(
        "INSERT INTO norms VALUES (?, ?, ?, ?, ?, ?, ?)", NORM_BANDS
    )

    end = date(2026, 8, 1)  # fixed so the seed is fully deterministic
    for cid, (first, last, sex, birth, archetype, start_bf, start_w, n_tests) in enumerate(CLIENTS, start=1):
        conn.execute(
            "INSERT INTO clients (id, first_name, last_name, sex, birthdate, email) VALUES (?, ?, ?, ?, ?, ?)",
            (cid, first, last, sex, birth, f"{first.lower()}.{last.lower()}@example.com"),
        )

        span_days = 540  # ~18 months
        base_rv = rng.uniform(1.0, 1.5) if sex == "F" else rng.uniform(1.3, 1.9)
        dates = sorted(rng.sample(range(span_days), n_tests))

        for i, day_offset in enumerate(dates):
            test_date = end - timedelta(days=span_days - day_offset)
            bf = bf_trajectory(archetype, start_bf, i, n_tests, rng)

            # Fat-mass change drives most of the weight change; lean drifts a little.
            start_fat = start_w * start_bf / 100
            start_lean = start_w - start_fat
            lean = start_lean * (1 + rng.uniform(-0.01, 0.02))
            weight = lean / (1 - bf / 100)

            rv = round(base_rv + rng.uniform(-0.05, 0.05), 2)
            temp = round(rng.uniform(27.0, 34.0), 1)
            dw = water_density(temp)
            db_ = body_density_from_bf(bf)
            ww = underwater_weight(weight, db_, rv, dw)

            fat_mass = weight * bf / 100
            conn.execute(
                """INSERT INTO tests (client_id, test_date, body_weight_kg, underwater_weight_kg,
                       residual_volume_l, water_temp_c, water_density, body_density,
                       body_fat_pct, fat_mass_kg, lean_mass_kg, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (cid, test_date.isoformat(), round(weight, 2), round(ww, 3), rv, temp, dw,
                 round(db_, 5), round(bf, 1), round(fat_mass, 2), round(weight - fat_mass, 2),
                 rng.choice(NOTE_POOL)),
            )

    conn.commit()
    conn.close()
    print(f"Seeded {db_path}")


if __name__ == "__main__":
    seed()
