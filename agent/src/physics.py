"""Hydrostatic weighing physics, shared by the seeder and the report math.

Equations used across the app (kept in one place so mock data, unit tests,
and the copilot's explanations all agree):

  Siri:        BF% = 495 / Db - 450          =>  Db = 495 / (BF% + 450)
  Hydrostatic: Db  = Wa / ((Wa - Ww) / Dw - RV)

where Wa = dry weight (kg), Ww = underwater weight (kg), Dw = water density,
RV = residual lung volume (L).
"""

# Water density (g/mL) at typical tank temperatures, 1 °C steps from 25–35 °C.
_WATER_DENSITY = {
    25: 0.99707, 26: 0.99681, 27: 0.99654, 28: 0.99626, 29: 0.99597,
    30: 0.99567, 31: 0.99537, 32: 0.99505, 33: 0.99473, 34: 0.99440,
    35: 0.99406,
}


def water_density(temp_c: float) -> float:
    lo = int(temp_c)
    hi = min(lo + 1, 35)
    lo = max(25, min(lo, 35))
    frac = temp_c - lo
    return round(_WATER_DENSITY[lo] + (_WATER_DENSITY[hi] - _WATER_DENSITY[lo]) * frac, 5)


def body_density_from_bf(body_fat_pct: float) -> float:
    return 495.0 / (body_fat_pct + 450.0)


def bf_from_body_density(body_density: float) -> float:
    return 495.0 / body_density - 450.0


def underwater_weight(dry_weight_kg: float, body_density: float,
                      residual_volume_l: float, water_density_: float) -> float:
    """Invert the hydrostatic equation: Ww = Wa - Dw * (Wa/Db + RV)."""
    return dry_weight_kg - water_density_ * (dry_weight_kg / body_density + residual_volume_l)


def body_density_from_weighing(dry_weight_kg: float, underwater_weight_kg: float,
                               residual_volume_l: float, water_density_: float) -> float:
    body_volume = (dry_weight_kg - underwater_weight_kg) / water_density_ - residual_volume_l
    return dry_weight_kg / body_volume
