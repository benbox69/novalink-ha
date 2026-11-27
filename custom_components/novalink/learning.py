"""What NovaLink learns about the room and the stove, without Home Assistant dependencies.

Model: rise of the room (°C/h) = gain of the power level - loss x (room - outdoor).
The loss is learnt while the stove rests, the gain of each level while it works. Only the last
measures count, through their median: one odd measure (a door, the sun) changes nothing.
Without an outdoor temperature, the plain rise of each level is learnt instead.
"""

from __future__ import annotations

from datetime import datetime
from statistics import median

from .const import (
    DEFAULT_LOSS,
    LOSS_RANGE,
    MIN_MEASURES,
    MIN_REST_GAP,
    PEAK_SMOKE,
    POWER_GAIN,
    USUAL_GAP,
    WEAK_FIRE,
    WEAK_FIRE_END,
)

Sample = list  # [°C/h, room - outdoor (°C) or None]


def loss_coefficient(rest: list[Sample]) -> float:
    """°C/h lost per °C of difference with the outdoor temperature."""
    values = [-rate / gap for rate, gap in rest if gap is not None and gap >= MIN_REST_GAP]
    if len(values) < MIN_MEASURES:
        return DEFAULT_LOSS
    low, high = LOSS_RANGE
    return min(max(median(values), low), high)


def expected_rise(samples: list[Sample], loss: float, gap: float | None) -> float | None:
    """Rise of the room (°C/h) at one power level for this difference with the outdoor; None while
    the level has not been measured enough."""
    if len(samples) < MIN_MEASURES:
        return None
    with_gap = [(rate, g) for rate, g in samples if g is not None]
    if gap is None or len(with_gap) < MIN_MEASURES:
        return median(rate for rate, _ in samples)
    return median(rate + loss * g for rate, g in with_gap) - loss * gap


def estimated_rises(
    levels: dict[str, list[Sample]], loss: float, gap: float | None, default: float, maximum: int
) -> dict[int, float]:
    """Expected rise of every level up to the maximum. A level not measured yet is guessed from the
    nearest one (each level brings about 20 % of the power 1 more), without any measure from
    `default`, the rise of whole cycles."""
    lost = 0.0 if gap is None else loss * gap
    known = {
        int(k): rise + lost for k, samples in levels.items() if (rise := expected_rise(samples, loss, gap)) is not None
    }
    # Whole cycles are mostly learnt around this difference with the outdoor temperature
    gains = known or {1: default + (0.0 if gap is None else loss * USUAL_GAP)}
    out = {}
    for level in range(1, maximum + 1):
        nearest = min(gains, key=lambda k: (abs(k - level), k))
        gain = gains[nearest] * (1 + POWER_GAIN * (level - 1)) / (1 + POWER_GAIN * (nearest - 1))
        out[level] = round(gain - lost, 3)
    return out


def needed_rise(temperature: float, goal: float, since: datetime, now: datetime, reach_hours: float) -> float:
    """Rise (°C/h) it takes to be at the goal in time; late, within the next hour."""
    left = max(reach_hours - (now - since).total_seconds() / 3600, 1.0)
    return (goal - temperature) / left


def normal_smoke(values: list[float]) -> float | None:
    """Usual difference between the smoke and the room at one power level."""
    return median(values) if len(values) >= MIN_MEASURES else None


def reference_smoke(levels: dict[str, list[float]], level: int, peak: float) -> float:
    """What the smoke of this level is compared with: its usual value, else the one of the nearest
    lower level (more power, hotter smoke), else the best of the current work."""
    for known in range(level, 0, -1):
        if (normal := normal_smoke(levels.get(str(known), []))) is not None:
            return max(normal, peak * PEAK_SMOKE) if known != level else normal
    return peak * PEAK_SMOKE


def is_weak(smoke: float, normal: float | None, was_weak: bool) -> bool:
    """The smoke is much colder than usual at this power level: the fire is dying (no more
    pellets, dirty brazier...)."""
    if normal is None or normal <= 0:
        return False
    return smoke < normal * (WEAK_FIRE_END if was_weak else WEAK_FIRE)
