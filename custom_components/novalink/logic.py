"""NovaLink decisions, independent of Home Assistant (testable on their own).

Everything is computed from a snapshot (`Inputs`); the controller applies the `Decision`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta

from .const import (
    AUTO,
    AWAY,
    BOOST,
    DEFAULT_OPTIONS,
    DELTAS,
    ECO,
    HYSTERESIS_PRESETS,
    IGNITION,
    KNOWN_CODES,
    MANUAL,
    MAX_STOVE_SETPOINT,
    MAX_TEMPERATURE_RELEASE,
    MIN_BURN_MARGIN,
    O_AWAY_TARGET,
    O_BOOST_TARGET,
    O_COMFORT_TARGET,
    O_DAY_START,
    O_DAY_TARGET,
    O_DELTA_ABOVE,
    O_DELTA_BELOW,
    O_ECO_TARGET,
    O_HYSTERESIS,
    O_MAX_TEMPERATURE,
    O_MIN_BURN,
    O_MIN_OFF,
    O_NIGHT_START,
    O_NIGHT_TARGET,
    O_PREHEAT,
    O_PREHEAT_MAX,
    O_TERM_DELTA,
    O_TERM_SETPOINT,
    OFF,
    PREHEAT_BELOW,
    PREHEAT_CHAIN,
    PREHEAT_CLIMB,
    PREHEAT_MIN,
    PREHEAT_STRATEGIES,
    RUNNING,
    STABLE,
    STATE_CODES,
    STOVE_REGULATED,
)


def normalize_options(stored: dict) -> dict:
    """Defaults + stored options. Older deltas (one "hysteresis", then one pair for every preset)
    become the deltas of each preset."""
    options = {**DEFAULT_OPTIONS, **stored}
    single = stored.get(O_HYSTERESIS)
    for below, above in DELTAS.values():
        for key, former in ((below, O_DELTA_BELOW), (above, O_DELTA_ABOVE)):
            value = stored.get(former, single)
            if key not in stored and value is not None:
                options[key] = value
    return options


def parse_state(value: str | None) -> int | None:
    """Stove state code from a numeric code or a text label; None when unknown."""
    if value is None:
        return None
    try:
        code = int(float(value))
    except ValueError, OverflowError:
        return STATE_CODES.get(value.strip().lower())
    return code if code in KNOWN_CODES else None


def parse_time(value: str) -> time:
    """'HH:MM' or 'HH:MM:SS' -> time."""
    return time(*[int(x) for x in str(value).split(":")][:3])


def is_night(now: datetime, day_start: time, night_start: time) -> bool:
    t = now.time()
    if day_start == night_start:
        return False
    if day_start < night_start:
        return not (day_start <= t < night_start)
    return night_start <= t < day_start


def next_occurrence(now: datetime, at: time) -> datetime:
    """Next (strictly future) occurrence of a time of day."""
    candidate = now.replace(hour=at.hour, minute=at.minute, second=at.second, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    return candidate


@dataclass
class Planning:
    """Day and night in Auto: now, and the next changes."""

    night: bool
    day_at: datetime  # next start of the day
    night_at: datetime  # next start of the night


def fixed_planning(now: datetime, options: dict) -> Planning:
    """From the day start and night start of the settings."""
    day_start, night_start = parse_time(options[O_DAY_START]), parse_time(options[O_NIGHT_START])
    return Planning(
        is_night(now, day_start, night_start), next_occurrence(now, day_start), next_occurrence(now, night_start)
    )


def entity_planning(now: datetime, options: dict, domain: str, state: str, attributes: dict) -> Planning | None:
    """From a day schedule: a `schedule` helper (on = day, `next_event`) or a Scheduler switch
    (`current_slot` = in a time slot = day, `next_trigger` = end of the slot or start of the next one).
    None when it cannot say (unavailable, Scheduler turned off): the fixed times apply."""
    fixed = fixed_planning(now, options)
    if domain == "schedule":
        if state not in ("on", "off"):
            return None
        day, change = state == "on", attributes.get("next_event")
    elif domain == "switch" and "current_slot" in attributes:
        if state in ("off", "unavailable", "unknown"):
            return None
        day, change = attributes.get("current_slot") is not None, attributes.get("next_trigger")
    else:
        return None
    if isinstance(change, str):
        try:
            change = datetime.fromisoformat(change)
        except ValueError:
            change = None
    if not isinstance(change, datetime) or change.tzinfo is None or change <= now:
        change = None
    if day:
        return Planning(False, fixed.day_at, change or fixed.night_at)
    return Planning(True, change or fixed.day_at, fixed.night_at)


def hysteresis_setpoint(options: dict, margin: float = 0) -> int:
    """Stove setpoint used when NovaLink decides itself.

    Above the highest target + delta above, so the stove does not modulate on its own before
    NovaLink stops it. It only depends on the options: no rewrite (EEPROM) at day / night changes.
    `margin`: regulating on a room sensor, the probe of the stove itself gets that much hotter.
    """
    highest = max(
        options[target] + options[DELTAS[preset][1]]
        for preset, target in (
            (ECO, O_ECO_TARGET),
            (AUTO, O_DAY_TARGET),
            (AUTO, O_NIGHT_TARGET),
            (AWAY, O_AWAY_TARGET),
        )
    )
    return min(math.ceil(highest + 1 + margin), MAX_STOVE_SETPOINT)


@dataclass
class Inputs:
    now: datetime
    enabled: bool  # hvac_mode heat
    preset: str
    options: dict
    temperature: float | None  # stove probe
    state: int | None  # state code, None when unavailable
    stove_setpoint: float | None  # current stove setpoint
    last_off: datetime | None  # last time the stove reached "off"
    heating_rate: float  # learnt °C/h
    preheat_until: datetime | None = None
    preheat_rate: float | None = None  # expected with the power of the pre-heat, else heating_rate
    preheat_extra: float = 0.0  # minutes of ignition, when the rate does not include it
    cooling: float = 0.0  # °C/h the room loses with the stove off (learnt loss x gap to the outdoor)
    term: bool = False  # a TERM contact is configured
    regulating: bool | None = None  # TERM open (modulation), None when unavailable
    manual_target: float | None = None  # target chosen in Manual
    target_override: float | None = None  # temporary target in another preset
    window_open: bool = False  # a window has been open long enough: pause
    probe_margin: float = 0  # regulating on a room sensor: see hysteresis_setpoint
    hottest: float | None = None  # highest probe: room or fallback
    burning_since: datetime | None = None
    false_start: bool = False  # lit on the stove probe, the room sensor is back
    stop_cycle: bool = False  # the user ends this heating, the preset stays
    cut_ignition: bool = False  # turned off by the user while it lights
    ignition_blocked: bool = False  # too many failed ignitions: wait for the user
    planning: Planning | None = None  # day and night from a schedule entity; None: the fixed times


@dataclass
class Decision:
    target: float | None = None
    preset_target: float | None = None  # from the settings (or Manual), without override
    low: float | None = None
    high: float | None = None
    action: str | None = None  # "on", "off" or None
    setpoint: int | None = None  # setpoint to write, None = leave it
    status: str = ""  # translatable key
    period: str | None = None  # "day", "night" or "preheat" in Auto
    period_until: datetime | None = None  # next day / night change in Auto
    preheat_until: datetime | None = None
    preheat_start: datetime | None = None  # foreseen, if the room stays as it is
    rest_until: datetime | None = None  # min off time still running
    burn_until: datetime | None = None  # min burn time holding a stop
    regulate: bool | None = None  # TERM: closed = work (False), open = modulation (True)
    work_below: float | None = None  # Comfort / Boost with TERM: back to work below


def preheat_lead(i: Inputs, temperature: float | None = None) -> float | None:
    """Minutes before day start the pre-heat has to begin: missing degrees / expected rise.

    `temperature`: the room temperature to start from, the present one by default."""
    o = i.options
    rate = i.heating_rate if i.preheat_rate is None else i.preheat_rate
    temperature = i.temperature if temperature is None else temperature
    if not o[O_PREHEAT] or temperature is None or rate <= 0:
        return None
    missing = o[O_DAY_TARGET] - temperature
    if missing < PREHEAT_MIN:
        return None
    return min(missing / rate * 60 + i.preheat_extra, o[O_PREHEAT_MAX])


def preheat_levels(strategy: str, low: int, maximum: int) -> tuple[int, int]:
    """(power a pre-heat strategy starts with, highest one it may climb to)."""
    start = min(low + PREHEAT_STRATEGIES.index(strategy), maximum)
    return start, min(start + PREHEAT_CLIMB, maximum)


def auto_target(i: Inputs) -> tuple[float, str, datetime | None]:
    """Auto target: (target, period, end of the running pre-heat)."""
    o = i.options
    p = i.planning or fixed_planning(i.now, o)
    if not p.night:
        return o[O_DAY_TARGET], "day", None
    # A pre-heat already started for this morning is held until day starts, otherwise the
    # target would fall back to night as soon as the room warms up.
    if i.preheat_until is not None and i.now < i.preheat_until:
        return o[O_DAY_TARGET], "preheat", i.preheat_until
    day = p.day_at
    lead = preheat_lead(i)
    if lead is not None and i.now >= day - timedelta(minutes=lead):
        return o[O_DAY_TARGET], "preheat", day
    # A night heating that would stop just before the pre-heat: stopped, the stove could not light
    # again in time (final cleaning + minimum off time), and it would cost one more ignition
    # (November 28: stop at 05:03, pre-heat due at 05:32, lit at 05:59, 6 min late).
    # The pre-heat foreseen from a warm room is late: stopped, the room cools down and the pre-heat
    # comes closer (November 29: foreseen at 05:42 when the night heating stopped at 04:29, due at
    # 05:14 once the room had cooled). So foreseen from the room as it will be after the chain time.
    chain = timedelta(minutes=o[O_MIN_OFF] + PREHEAT_CHAIN)
    if i.state in STABLE and i.temperature is not None:
        cooled = i.temperature - max(i.cooling, 0.0) * chain.total_seconds() / 3600
        later = preheat_lead(i, cooled)
        if later is not None and i.now >= day - timedelta(minutes=later) - chain:
            return o[O_DAY_TARGET], "preheat", day
    return o[O_NIGHT_TARGET], "night", None


def _override(d: Decision, i: Inputs) -> None:
    d.preset_target = d.target
    if i.target_override is not None and i.preset != MANUAL:
        d.target = i.target_override


def _term_setpoint(i: Inputs) -> int | None:
    wanted = int(i.options[O_TERM_SETPOINT])
    return wanted if i.stove_setpoint is not None and i.stove_setpoint != wanted else None


def decide(i: Inputs) -> Decision:
    d = _decide(i)
    if i.stop_cycle and (i.state in STABLE or i.state in IGNITION):
        d.action, d.burn_until = "off", None
    # Last safety net, whatever the preset
    limit = i.options[O_MAX_TEMPERATURE]
    if i.enabled and i.hottest is not None:
        if i.hottest >= limit and i.state in RUNNING:
            d.status, d.burn_until = "too_hot", None
            d.regulate = True if i.term else None
            d.action = "off" if i.state in STABLE else None
        elif d.action == "on" and i.hottest > limit - MAX_TEMPERATURE_RELEASE:
            d.status, d.action = "too_hot", None
    return d


def _decide(i: Inputs) -> Decision:
    o = i.options
    d = Decision()
    min_off = timedelta(minutes=o[O_MIN_OFF])
    rested = i.state == OFF and not i.ignition_blocked and (i.last_off is None or i.now - i.last_off >= min_off)
    if i.state == OFF and not rested and not i.ignition_blocked:
        d.rest_until = i.last_off + min_off

    if not i.enabled:
        d.status = "off"
        d.regulate = True if i.term else None  # no heat demand
        if i.state in STABLE or i.cut_ignition:
            d.action = "off"
        return d

    if i.window_open:
        # Pause: no ignition, stop as soon as the stove is stable; resumes when closed. The
        # target stays the one that will apply.
        d = _decide(replace(i, window_open=False))
        d.status, d.setpoint, d.burn_until = "window", None, None
        d.regulate = True if i.term else None
        d.action = "off" if i.state in STABLE else None
        return d

    if i.preset in STOVE_REGULATED:
        if i.preset == MANUAL and i.manual_target is not None:
            d.target = i.manual_target
        else:
            d.target = o[O_BOOST_TARGET] if i.preset == BOOST else o[O_COMFORT_TARGET]
        _override(d, i)
        d.status = i.preset
        if rested:
            d.action = "on"
        if not i.term:
            # The stove regulates on its own setpoint
            wanted = min(round(d.target), MAX_STOVE_SETPOINT)
            if i.stove_setpoint is not None and i.stove_setpoint != wanted:
                d.setpoint = wanted
            return d
        # The TERM contact decides. The stove heats when its probe OR the contact asks for it,
        # so its setpoint stays low, once and for all (own probe as a backup).
        d.setpoint = _term_setpoint(i)
        d.work_below = d.target - o[O_TERM_DELTA]
        if i.temperature is not None:
            if i.temperature >= d.target:
                d.regulate = True
            elif i.temperature <= d.work_below:
                d.regulate = False
        return d

    if i.preset not in HYSTERESIS_PRESETS:
        d.status = "unknown"
        return d

    if i.preset == AUTO:
        d.target, d.period, d.preheat_until = auto_target(i)
        p = i.planning or fixed_planning(i.now, o)
        d.period_until = d.preheat_until or (p.night_at if d.period == "day" else p.day_at)
        d.status = {"day": "auto_day", "night": "auto_night"}.get(d.period, "preheat")
        if d.period == "night" and (lead := preheat_lead(i)) is not None:
            d.preheat_start = p.day_at - timedelta(minutes=lead)
    elif i.preset == ECO:
        d.target, d.status = o[O_ECO_TARGET], "eco"
    else:
        d.target, d.status = o[O_AWAY_TARGET], AWAY

    _override(d, i)
    below, above = DELTAS[i.preset]
    d.low, d.high = d.target - o[below], d.target + o[above]
    if d.status == "preheat":
        # Every minute counts: do not wait for the ignition threshold of the day
        d.low = d.target - PREHEAT_BELOW
    if i.term:
        d.setpoint = _term_setpoint(i)
        d.regulate = False  # contact closed: full work until the stop threshold
    elif i.stove_setpoint is not None and i.stove_setpoint < min(
        math.ceil(d.high + 1 + i.probe_margin), MAX_STOVE_SETPOINT
    ):
        # The stove setpoint must stay above the current stop threshold. Only written when it
        # is too low for the current target, straight to the value that suits every target:
        # another actor lowering it at night (within what the night needs) causes no rewrite.
        d.setpoint = max(
            hysteresis_setpoint(o, i.probe_margin),
            min(math.ceil(d.high + 1 + i.probe_margin), MAX_STOVE_SETPOINT),
        )
    if i.temperature is not None:
        if i.temperature <= d.low and rested:
            d.action = "on"
        elif i.false_start and i.temperature >= d.target and i.state in STABLE:
            d.action = "off"  # the room never needed it
        elif i.temperature >= d.high and i.state in STABLE:
            if i.burning_since is not None and i.temperature < d.high + MIN_BURN_MARGIN:
                until = i.burning_since + timedelta(minutes=o[O_MIN_BURN])
                if i.now < until:
                    d.burn_until = until
                    return d
            d.action = "off"
    return d


def quiet_night_power(
    night: bool, enabled: bool, max_power: int, current: int | None, saved: int | None
) -> tuple[int | None, int | None]:
    """Quiet night: (power to write or None, saved power to keep).

    At night, caps the power and remembers the previous one; in the morning, restores it.
    """
    if current is None:
        return None, saved
    if night and enabled:
        if current > max_power:
            return max_power, saved if saved is not None else current
        return None, saved
    if saved is not None:
        return (saved if saved != current else None), None
    return None, None


def adapt_power(
    *,
    now: datetime,
    current: int | None,
    preferred: int,
    maximum: int,
    working_since: datetime | None,
    last_change: datetime | None,
    step_minutes: float,
    temperature: float | None,
    goal: float | None,
    rise_rate: float | None,
    needed: float | None,
    weak_fire: bool = False,
    lower_at_goal: bool = True,
    settle_at: float | None = None,
) -> int | None:
    """Adaptive power: new power level to write, or None.

    - above the allowed maximum (quiet night): back to the maximum at once;
    - otherwise one level at a time, at most once per step, only while the stove works:
      up when the room rises slower than needed (not with a weak fire: more pellets would not
      help). Down only once the goal is reached, with `lower_at_goal` (the stove goes on): a short
      heating at a higher power is better than a long one.

    `goal`: the temperature where the stove stops (stop threshold), or the target when it regulates
    on its own.
    `settle_at`: once the room is there (the day target after a pre-heat), back to the preferred power
    at once and never up: the rest of the way to the stop threshold is done gently (November 29:
    power 4 of the pre-heat kept after day start, the room at 20.1 °C for a stop at 21).
    """
    if current is None:
        return None
    if current > maximum:
        return maximum
    if working_since is None or temperature is None or goal is None:
        return None
    preferred = min(preferred, maximum)
    if settle_at is not None and temperature >= settle_at:
        return preferred if current > preferred else None
    step = timedelta(minutes=step_minutes)
    if now - working_since < step or (last_change is not None and now - last_change < step):
        return None
    if temperature >= goal:
        return current - 1 if current > preferred and lower_at_goal else None
    if rise_rate is None or needed is None or weak_fire or current >= maximum:
        return None
    return current + 1 if rise_rate < 0.9 * needed else None


def measure_rise(reports: list[tuple[datetime, float]], min_minutes: float) -> float | None:
    """Temperature rise (°C/h) up to the last report, from the closest report at least
    min_minutes older. Only real reports: a value held since then says nothing."""
    if not reports:
        return None
    t1, v1 = reports[-1]
    for t0, v0 in reversed(reports[:-1]):
        hours = (t1 - t0).total_seconds() / 3600
        if hours * 60 >= min_minutes:
            return (v1 - v0) / hours
    return None


def cycle_power(needed: float, preferred: int, maximum: int, estimates: dict[int, float], highest_known: int) -> int:
    """Power to light a cycle with: the lowest one estimated to be fast enough, from the preferred
    one up, at most one level above what was already measured (or preferred)."""
    preferred = min(preferred, maximum)
    top = min(maximum, max(preferred, highest_known) + 1)
    best = preferred
    for level in range(preferred, top + 1):
        if level not in estimates:
            break
        if level == preferred or estimates[level] > estimates[best] + 0.05:
            best = level
        if estimates[best] >= needed:
            break
    return best


def preheat_power(
    missing: float,
    hours_left: float,
    measured: float | None,
    current: int,
    maximum: int,
    reached: int | None = None,
) -> int | None:
    """Next power level of a running pre-heat, to be on time: compares what the room does with
    what is needed. Never down while the target is not reached, except to the maximum; once it is,
    down to `reached` (the preferred power) until the day starts. None = keep."""
    if current > maximum:
        return maximum
    if missing <= 0 and reached is not None and current > reached:
        return reached
    if measured is None or missing <= 0 or hours_left < 0.25:
        return None
    needed = missing / hours_left
    if measured < 0.9 * needed and current < maximum and missing >= 0.3:
        return current + 1
    return None


def rate_for_outdoor(history: list[list[float]], outdoor: float | None, fallback: float) -> float:
    """Heating rate expected for this outdoor temperature.

    Straight line through the learnt cycles [outdoor, °C/h] once there are enough of them over
    a wide enough range; the average learnt rate otherwise.
    """
    if outdoor is None or len(history) < 4:
        return fallback
    xs = [h[0] for h in history]
    ys = [h[1] for h in history]
    if max(xs) - min(xs) < 3:
        return fallback
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    var = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / var
    return round(min(max(my + slope * (outdoor - mx), 0.1), 10.0), 2)


def measured_rate(t_start: float, t_end: float, hours: float) -> float | None:
    """Heating rate (°C/h) of one full cycle; None when not usable."""
    if hours < 0.5 or t_end - t_start < 0.5:
        return None
    return round(min(max((t_end - t_start) / hours, 0.1), 10.0), 2)


def learn_heating_rate(previous: float, t_start: float, t_end: float, hours: float) -> float | None:
    """Moving average of the heating rate (°C/h) over a full cycle; None when not usable."""
    measured = measured_rate(t_start, t_end, hours)
    if measured is None:
        return None
    return round(min(max(0.7 * previous + 0.3 * measured, 0.1), 10.0), 2)
