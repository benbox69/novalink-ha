"""How fast the room heats: reports of the sensor, rates learnt per power level, pre-heat plan and
its correction, weak fire."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from statistics import median

from homeassistant.util import dt as dt_util

from ..const import (
    AUTO,
    BRAZIER_CLEANING,
    BURNING,
    CONF_FALLBACK_TEMPERATURE,
    CONF_POWER,
    CONF_SETPOINT,
    CONF_SMOKE,
    CONF_TEMPERATURE,
    CONF_TERM,
    FIRE_SETTLE,
    FRESH,
    HYSTERESIS_PRESETS,
    IGNITION,
    KEPT_MEASURES,
    KEPT_REST,
    MAX_RATE,
    MEASURE_MINUTES,
    MIN_MEASURES,
    O_ADAPTIVE_POWER,
    O_DAY_TARGET,
    O_MAX_POWER,
    O_POWER_STEP,
    O_PREHEAT_STRATEGY,
    O_REACH,
    OFF,
    PREHEAT_IGNITION,
    PREHEAT_KEPT,
    PREHEAT_MIN_GAIN,
    PREHEAT_RATIO_MAX,
    PREHEAT_RATIO_MIN,
    REPEAT_SETTLE,
    REST_SETTLE,
    RUNNING,
    SMOKE_AVERAGE,
    STOVE_REGULATED,
    UNREACHABLE_ALERT,
    WEAK_FIRE_ALERT,
    WORK,
)
from ..learning import (
    estimated_rises,
    expected_rise,
    is_weak,
    loss_coefficient,
    needed_rise,
    reference_smoke,
)
from ..logic import (
    Decision,
    learn_heating_rate,
    measure_rise,
    measured_rate,
    preheat_levels,
    rate_for_outdoor,
)
from .util import float_state, fmt


class HeatingMixin:
    """Part of StoveController."""

    def heating_rate(self) -> float:
        """Learnt heating rate, for the current outdoor temperature when known."""
        return rate_for_outdoor(self.state["rate_history"], self.outdoor(), self.state["heating_rate"])

    def _learn(self, now: datetime) -> None:
        cycle, self.state["cycle"] = self.state["cycle"], None
        t_end = self.temperature()
        if not cycle or cycle.get("temperature") is None or t_end is None:
            return
        room = self.entity(CONF_TEMPERATURE)
        if cycle.get("source") != room or self.temperature_source() != room:
            return  # partly measured on the stove probe
        # Only full-power cycles (hysteresis presets) measure the real heating rate
        if cycle.get("preset") not in HYSTERESIS_PRESETS or self.preset not in HYSTERESIS_PRESETS:
            return
        hours = (now - dt_util.parse_datetime(cycle["start"])).total_seconds() / 3600
        rate = learn_heating_rate(self.state["heating_rate"], cycle["temperature"], t_end, hours)
        if rate is not None:
            self.state["heating_rate"] = rate
        measured, outdoor = measured_rate(cycle["temperature"], t_end, hours), self.outdoor()
        if measured is not None and outdoor is not None:
            history = [*self.state["rate_history"], [round(outdoor, 1), measured]]
            self.state["rate_history"] = history[-30:]

    def _reports(self) -> list[tuple[datetime, float]]:
        return [(dt_util.parse_datetime(t), v) for t, v in self.state["reports"]]

    def _sample(self, now: datetime, code: int | None, temperature: float | None) -> None:
        """Keeps the real reports of the sensor, measures how fast the room rises, and learns it
        for each power level."""
        self.rise = None
        entity_id = self.entity(CONF_TEMPERATURE)
        if temperature is None or self.temperature_source() != entity_id or float_state(self.hass, entity_id) is None:
            return  # on the probe, or a short loss: no new report
        reported = self.hass.states.get(entity_id).last_reported
        reports = self._reports()
        restored = reported - self._started_at < timedelta(minutes=2) and bool(reports)
        new = not reports or (
            reported > reports[-1][0]
            and (
                temperature != reports[-1][1]
                # Home Assistant repeats the former value when it starts: not a report
                or (not restored and reported - reports[-1][0] >= timedelta(minutes=5))
            )
        )
        # The same value again may be followed by the new one a few seconds later
        repeat = bool(reports) and temperature == reports[-1][1] and reported > reports[-1][0]
        if not repeat:
            self._repeat_since = None
        else:
            self._repeat_since = self._repeat_since or dt_util.utcnow()
            settling = dt_util.utcnow() - self._repeat_since < timedelta(seconds=REPEAT_SETTLE)
            if settling:
                new = False
        if new:
            reports = [x for x in reports if x[0] >= reported - timedelta(hours=12)][-200:]
            reports.append((reported, temperature))
            self.state["reports"] = [[t.isoformat(), v] for t, v in reports]
            self._save()
        working = self.state["working_since"]
        if code == OFF:
            if new:
                self._learn_rest(reports)
        elif code is not None:
            self._rest_mark = None
        if code not in (WORK, BRAZIER_CLEANING) or working is None or self.regulating():
            self._rate_mark = None
            return
        if new:
            self._learn_power(reports, working)
        if now - reported > timedelta(minutes=FRESH) or (repeat and settling):
            return
        # Not the ignition, which is slower; a report just before a power change is good enough
        since = working - timedelta(minutes=5)
        if (changed := self.state["power_changed"]) is not None:
            since = max(since, changed - timedelta(minutes=20))
        # The last report may repeat the same value without being kept: it counts now
        points = [x for x in reports if x[0] >= since]
        if points and reported > points[-1][0]:
            points.append((reported, temperature))
        self.rise = measure_rise(points, max(30, self.options[O_POWER_STEP] * 2 / 3))

    def _measure(
        self, reports: list[tuple[datetime, float]], start: datetime, mark: datetime | None
    ) -> tuple[datetime | None, list | None]:
        """(mark of the next measure, measure [°C/h, room - outdoor]) from the last report."""
        when, value = reports[-1]
        if mark is None or mark < start:
            return (when if when >= start else None), None
        former = next((v for t, v in reports if t == mark), None)
        hours = (when - mark).total_seconds() / 3600
        if former is None:
            return when, None
        if hours * 60 < MEASURE_MINUTES:
            return mark, None
        rate, outdoor = (value - former) / hours, self.outdoor()
        if abs(rate) > MAX_RATE or self._window_since is not None:
            return when, None
        gap = None if outdoor is None else round((value + former) / 2 - outdoor, 2)
        return when, [round(rate, 3), gap]

    def _learn_power(self, reports: list[tuple[datetime, float]], working: datetime) -> None:
        """One measure per 40 min of work at the same power."""
        level = self.power_level()
        if level is None or self.preset not in HYSTERESIS_PRESETS or self.weak_fire:
            self._rate_mark = None
            return
        start = working + timedelta(minutes=15)
        if (changed := self.state["power_changed"]) is not None and changed > start:
            start = changed
        if self._fire is not None and self._fire["since"] > start:
            start = self._fire["since"]  # power changed by hand
        self._rate_mark, measure = self._measure(reports, start, self._rate_mark)
        if measure is not None:
            kept = [*self.state["level_measures"].get(str(level), []), measure]
            self.state["level_measures"] = {**self.state["level_measures"], str(level): kept[-KEPT_MEASURES:]}
            self._save()

    def _learn_rest(self, reports: list[tuple[datetime, float]]) -> None:
        """How fast the room cools down on its own."""
        start = self.state["last_off"] or self._started_at
        self._rest_mark, measure = self._measure(reports, start + timedelta(minutes=REST_SETTLE), self._rest_mark)
        if measure is not None and measure[1] is not None:
            self.state["rest_measures"] = [*self.state["rest_measures"], measure][-KEPT_REST:]
            self._save()

    def heat_loss(self) -> float:
        """°C/h lost per °C over the outdoor temperature."""
        return loss_coefficient(self.state["rest_measures"])

    def cooling(self, temperature: float | None) -> float:
        """°C/h the room loses with the stove off, 0 when unknown."""
        outdoor = self.outdoor()
        if temperature is None or outdoor is None:
            return 0.0
        return max(self.heat_loss() * (temperature - outdoor), 0.0)

    def estimated_rates(self, goal: float, maximum: int) -> dict[int, float]:
        """Expected rise of every level, measured or guessed, half way to the goal."""
        temperature, outdoor = self.temperature(), self.outdoor()
        gap = None if temperature is None or outdoor is None else (temperature + goal) / 2 - outdoor
        return estimated_rises(self.state["level_measures"], self.heat_loss(), gap, self.heating_rate(), maximum)

    def _highest_known(self) -> int:
        """Highest power level measured enough."""
        known = [int(k) for k, v in self.state["level_measures"].items() if len(v) >= MIN_MEASURES]
        return max(known, default=0)

    def preheat_plan(self) -> tuple[int | None, int | None, float, float]:
        """(starting power, highest power, expected °C/h, minutes of ignition to add) of the pre-heat
        strategy. The rise of whole cycles, ignition included, until a level has been measured."""
        o = self.options
        factor = self.preheat_factor()
        if not self.entity(CONF_POWER) or not o[O_ADAPTIVE_POWER]:
            return None, None, self.heating_rate() * factor, 0.0
        low, high = self.power_range()
        start, top = preheat_levels(o[O_PREHEAT_STRATEGY], low, max(min(int(o[O_MAX_POWER]), high), low))
        if not self._highest_known():
            return start, top, self.heating_rate() * factor, 0.0
        rise = self.estimated_rates(o[O_DAY_TARGET], top)[start]
        return start, top, max(rise, 0.05) * factor, PREHEAT_IGNITION

    def preheat_factor(self) -> float:
        """Real / expected rise of the last pre-heats (median): a cold room heats faster than the
        steady work the rates are learnt from (November 27: 1.75 °C/h instead of 1.14)."""
        ratios = self.state["preheat_ratios"]
        return median(ratios) if ratios else 1.0

    def _track_preheat(self, now: datetime, d: Decision, temperature: float | None, code: int | None) -> None:
        """Measures each pre-heat at the power it started with: from its ignition (or from its start
        when the stove already burns) to the target, the day start or the first power change."""
        run = self.state["preheat_run"]
        if run is None:
            return
        if self.preset != AUTO or not self.enabled or self._window_since is not None:
            self.state["preheat_run"] = None
            self._save()
            self._log("Pre-heat not measured (preset or window changed)")
            return
        if run["start"] is None:
            # Waiting for the ignition (minimum off time, November 28: 27 min)
            if d.status != "preheat":
                self.state["preheat_run"] = None
                self._save()
            elif code in IGNITION or (code in BURNING and temperature is not None):
                run["start"], run["from"] = now.isoformat(), temperature
                self._save()
            return
        start = dt_util.parse_datetime(run["start"])
        changed = self.state["power_changed"]
        power_changed = run["power"] is not None and changed is not None and changed > start + timedelta(minutes=2)
        reached = temperature is not None and temperature >= run["target"]
        if not power_changed and not reached and d.status == "preheat":
            return
        self.state["preheat_run"] = None
        self._save()
        if temperature is None:
            return
        level = self.power_level()
        if not power_changed and run["power"] is not None and level is not None and level != run["power"]:
            # Not at the power it was planned for: the expected rise says nothing about it
            self._log(f"Pre-heat not measured (power {level} instead of {run['power']})")
            return
        hours = (now - start).total_seconds() / 3600 - run["ignition"] / 60
        gain = temperature - run["from"]
        if hours < 0.25 or gain < PREHEAT_MIN_GAIN:
            return
        ratio = min(max(gain / hours / run["base"], PREHEAT_RATIO_MIN), PREHEAT_RATIO_MAX)
        self.state["preheat_ratios"] = [*self.state["preheat_ratios"], round(ratio, 3)][-PREHEAT_KEPT:]
        self._log(
            f"Pre-heat measured: {gain:.1f} °C in {hours:.1f} h ({gain / hours:.2f} °C/h, {run['base']:.2f} expected), "
            f"correction now ×{self.preheat_factor():.2f}"
        )
        self._save()

    def power_rates(self, goal: float | None = None) -> dict[int, float]:
        """Expected rise per power level, with the present outdoor temperature, half way to the goal."""
        temperature, outdoor = self.temperature(), self.outdoor()
        gap = None
        if temperature is not None and outdoor is not None:
            gap = (temperature if goal is None else (temperature + goal) / 2) - outdoor
        loss = self.heat_loss()
        rates = {
            int(level): expected_rise(samples, loss, gap) for level, samples in self.state["level_measures"].items()
        }
        return {level: round(rate, 2) for level, rate in sorted(rates.items()) if rate is not None}

    def _modulates(self) -> bool:
        """The stove may be working below its power level, on its own setpoint (November 25: in Boost
        at power 1 instead of 2, its smoke looked like a weak fire)."""
        if self.entity(CONF_TERM):
            return False  # the contact decides, see `regulating`
        if self.preset in STOVE_REGULATED:
            return True
        probe = self.entity(CONF_FALLBACK_TEMPERATURE) or self.entity(CONF_TEMPERATURE)
        heat, setpoint = float_state(self.hass, probe), float_state(self.hass, self.entity(CONF_SETPOINT))
        return heat is not None and setpoint is not None and heat >= setpoint

    def _watch_fire(self, now: datetime, code: int | None, temperature: float | None) -> None:
        """Smoke much colder than usual at this power level: more power would not help, and what
        the room does meanwhile says nothing about the stove."""
        smoke, level = float_state(self.hass, self.entity(CONF_SMOKE)), self.power_level()
        lost = code is None or smoke is None or level is None or temperature is None
        if lost and self._fire is not None and now - self._fire["last"] < timedelta(minutes=UNREACHABLE_ALERT):
            return  # a short loss: nothing new
        if lost or code not in (WORK, BRAZIER_CLEANING) or self.regulating() or self._modulates():
            self._fire, self.weak_fire, self._weak_since = None, False, None
            if not lost:
                self._clear("weak_fire")
            return
        excess = smoke - temperature
        fire = self._fire
        if fire is None or fire["level"] != level:
            self._fire = {"level": level, "since": now, "last": now, "mark": None, "value": excess, "peak": 0.0}
            return
        elapsed = (now - fire["last"]).total_seconds() / 60
        fire["last"] = now
        fire["value"] += (excess - fire["value"]) * (1 - math.exp(-max(elapsed, 0) / SMOKE_AVERAGE))
        if now - fire["since"] < timedelta(minutes=FIRE_SETTLE):
            return
        known = self.state["smoke_levels"].get(str(level), [])
        fire["peak"] = max(fire["peak"], fire["value"])
        normal = reference_smoke(self.state["smoke_levels"], level, fire["peak"])
        self.weak_fire = is_weak(fire["value"], normal, self.weak_fire)
        if fire["mark"] is None or now - fire["mark"] >= timedelta(minutes=MEASURE_MINUTES):
            # Always kept: a lasting change (other pellets) becomes the new usual value
            fire["mark"] = now
            self.state["smoke_levels"] = {
                **self.state["smoke_levels"],
                str(level): [*known, round(fire["value"], 1)][-KEPT_MEASURES:],
            }
            self._save()
        if not self.weak_fire:
            self._weak_since = None
            self._clear("weak_fire")
            return
        self._weak_since = self._weak_since or now
        self._weak_seen = (self._weak_since, now)
        if now - self._weak_since >= timedelta(minutes=WEAK_FIRE_ALERT):
            self._alert(
                "weak_fire",
                smoke=fmt(round(fire["value"] + temperature)),
                usual=fmt(round(normal + temperature)),
                level=level,
            )

    def _goal(self, d: Decision) -> float | None:
        """Where the heating ends: warming up to the target only would leave the stove running for
        hours between the target and the stop threshold."""
        if d.status in ("too_hot", "window"):
            return None
        return d.high if self.preset in HYSTERESIS_PRESETS and d.high is not None else d.target

    def _track_goal(self, now: datetime, code: int | None, d: Decision) -> None:
        """Since when the stove works towards the current goal, and the rise it takes."""
        goal, temperature = self._goal(d), self.temperature()
        self.needed = None
        if code is None:
            return  # lost for a while
        if code not in RUNNING or goal is None or d.status == "preheat" or self.regulating():
            if self.state["reach_goal"] is not None:
                self.state["reach_goal"] = self.state["reach_since"] = None
                self._save()
            return
        if self.state["reach_goal"] is None or abs(goal - self.state["reach_goal"]) > 0.05:
            self.state["reach_goal"], self.state["reach_since"] = goal, now
            self._save()
        if temperature is not None and temperature < goal:
            self.needed = needed_rise(temperature, goal, self.state["reach_since"], now, self.options[O_REACH])
