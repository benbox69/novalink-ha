"""Pellet level from a distance sensor above the pellets: level, calibration, learnt consumption.

Everything is learnt in metres of distance, so a new calibration (full / empty) only changes the
level shown, never what was learnt. Kilograms come from the capacity of the full hopper.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from itertools import pairwise
from statistics import median

DEFAULT_FULL = 0.08  # m: 8 cm = 100 %
DEFAULT_EMPTY = 0.68  # m: from 23 cm ≈ 75 % (straight line, not measured)
MIN_SPAN = 0.05  # m between full and empty
KEPT = 12  # measures kept per power level
SEGMENT_MIN = 45  # min: shortest steady burn giving a measure
SEGMENT_MAX = 120  # min: a longer burn gives several measures
SEGMENT_SAMPLES = 20  # readings needed in a measure
MAX_DROP = 0.2  # m/h: faster is a wrong reading
OUTLIER = 2.5  # a measure this many times away from the usual one is a wrong reading
REFILL_STEP = 0.02  # m: the pellets rose by more, someone poured some
SPIKE = 0.02  # m from the readings around: left out
SPIKE_SPAN = 7  # readings on each side
DEFAULT_RATES = (0.6, 0.9, 1.2, 1.5, 1.8)  # kg/h per power level until measured
LOW_LEVEL_CLEAR = 5  # %: the low level alert clears this much above its threshold
NIGHT_MARGIN = 1.2  # pellets needed for the night: last night (or the pre-heat) + 20 %


def level(distance: float, full: float, empty: float) -> float:
    """Level in %, 0 to 100."""
    return min(max((empty - distance) / (empty - full) * 100, 0.0), 100.0)


def slope(samples: list[tuple[datetime, float]]) -> float | None:
    """Growth of the distance, m/h (positive: pellets going down): median of the slopes between
    every two readings, so a few wrong readings do not count."""
    t0 = samples[0][0] if samples else None
    points = [((t - t0).total_seconds() / 3600, d) for t, d in samples]
    slopes = [(b[1] - a[1]) / (b[0] - a[0]) for i, a in enumerate(points) for b in points[i + 1 :] if b[0] > a[0]]
    return median(slopes) if slopes else None


def without_spikes(samples: list[tuple[datetime, float]]) -> list[tuple[datetime, float]]:
    """Leaves out the readings far from their neighbours: lid opened for a few minutes (the
    sensor then sees farther), a wrong reading."""
    out = []
    for i, (t, d) in enumerate(samples):
        around = median(v for _, v in samples[max(0, i - SPIKE_SPAN) : i + SPIKE_SPAN + 1])
        if abs(d - around) <= SPIKE:
            out.append((t, d))
    return out


def segment_drop(samples: list[tuple[datetime, float]]) -> float | None:
    """Drop of a steady burn, m/h, or None when it cannot be trusted."""
    samples = without_spikes(samples)
    if len(samples) < SEGMENT_SAMPLES:
        return None
    if samples[-1][0] - samples[0][0] < timedelta(minutes=SEGMENT_MIN):
        return None
    if any(b - a < -REFILL_STEP for (_, a), (_, b) in pairwise(samples)):
        return None  # pellets added meanwhile, or the lid open for long
    s = slope(samples)
    return s if s is not None and 0 < s < MAX_DROP else None


def keep(values: list[float], value: float) -> list[float]:
    return [*values, round(value, 5)][-KEPT:]


def plausible(values: list[float], drop: float) -> bool:
    """A new measure of a power level, against the ones already kept: from two of them on, one more
    than OUTLIER times away from their median is a wrong reading (November 28: 9 cm/h and 0.06 cm/h
    at power 2, about 1.9 usually)."""
    if len(values) < 2:
        return True
    usual = median(values)
    return usual / OUTLIER <= drop <= usual * OUTLIER


def cleaned(values: list[float]) -> list[float]:
    """Measures kept before the check above: the ones far from the median of all are left out."""
    if len(values) < 3:
        return values
    usual = median(values)
    return [v for v in values if usual / OUTLIER <= v <= usual * OUTLIER]


def consumption(drops: dict[str, list[float]], capacity: float, full: float, empty: float) -> dict:
    """Learnt consumption per power level, %/h and kg/h."""
    kg = capacity / (empty - full)  # kg per metre of distance
    out: dict[int, dict] = {}
    for key, values in sorted(drops.items(), key=lambda kv: int(kv[0])):
        if not values:
            continue
        m_h = median(values)
        out[int(key)] = {
            "percent_h": round(m_h / (empty - full) * 100, 2),
            "kg_h": round(m_h * kg, 2),
            "measures": len(values),
        }
    return out


def extra_per_level(rates: dict[int, dict]) -> dict[int, float]:
    """kg/h burnt in addition to the next lower measured level."""
    known = [(p, r["kg_h"]) for p, r in sorted(rates.items())]
    return {p: round(kg - prev, 2) for (_, prev), (p, kg) in pairwise(known)}


def kg_rate(level: int, learnt: dict[int, float]) -> float:
    """kg/h at a power level: learnt, or from the nearest learnt level in the ratio of the
    defaults, or the default."""
    level = min(max(level, 1), len(DEFAULT_RATES))
    if level in learnt:
        return learnt[level]
    if not learnt:
        return DEFAULT_RATES[level - 1]
    near = min(learnt, key=lambda p: (abs(p - level), p))
    near_default = DEFAULT_RATES[min(max(near, 1), len(DEFAULT_RATES)) - 1]
    return round(learnt[near] * DEFAULT_RATES[level - 1] / near_default, 2)
