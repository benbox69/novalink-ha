"""Pellets: level of the hopper, stock, consumption learnt per power level, night check."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.exceptions import ServiceValidationError

from .. import pellets
from ..const import (
    AUTO,
    BRAZIER_CLEANING,
    BURNING,
    CONF_PELLET_LEVEL,
    DOMAIN,
    O_HOPPER_KG,
    O_NIGHT_PELLETS,
    O_PELLET_KWH,
    O_PREHEAT,
    O_PREHEAT_MAX,
    WORK,
)
from .util import float_state


class HopperMixin:
    """Part of StoveController."""

    def pellet_rate(self) -> float:
        """Pellets burnt now, kg/h."""
        code = self.stove_code()
        if code not in (WORK, BRAZIER_CLEANING):
            return 0.0
        return self.kg_rate(1 if self.regulating() else (self.power_level() or 1))

    def energy_total(self) -> float:
        """kWh of the pellets burnt since NovaLink was installed (the kg counted before 2.19.1 at the
        energy set now)."""
        if self.state["energy_total"] is None:
            self.state["energy_total"] = self.state["pellets_total"] * float(self.options[O_PELLET_KWH])
        return self.state["energy_total"]

    def kg_rate(self, level: int) -> float:
        """kg/h at a power level: learnt from the pellet level, else estimated."""
        return pellets.kg_rate(level, {p: r["kg_h"] for p, r in self.hopper_rates().items()})

    def _accumulate(self, now: datetime, code: int | None) -> None:
        """Pellets burnt and burning hours since the last evaluation (gaps after a restart or a
        lost connection are not counted)."""
        last, self._last_accum = self._last_accum, now
        if last is None or code is None:
            return
        hours = (now - last).total_seconds() / 3600
        if not 0 < hours <= 0.1:
            return
        kg = self.pellet_rate() * hours
        if kg > 0:
            self.state["pellets_today"] += kg
            self.state["pellets_total"] += kg
            # Each kg with the energy set at that time: changing the setting never rewrites the past
            self.state["energy_total"] = self.energy_total() + kg * float(self.options[O_PELLET_KWH])
            if self.state["night_from"] is not None:
                self.state["night_kg"] += kg
            self._save()
        if code in BURNING:
            self.state["hours_cleaning"] += hours
            self.state["hours_service"] += hours
            self._save()

    def hopper_distance(self) -> float | None:
        """Distance to the pellets, m (sensor in m, cm or mm)."""
        entity_id = self.entity(CONF_PELLET_LEVEL)
        value = float_state(self.hass, entity_id)
        if value is None:
            return None
        unit = self.hass.states.get(entity_id).attributes.get("unit_of_measurement")
        return value * {"cm": 0.01, "mm": 0.001}.get(unit, 1.0)

    def hopper_bounds(self) -> tuple[float, float]:
        full = self.state["hopper_full"]
        empty = self.state["hopper_empty"]
        return (pellets.DEFAULT_FULL if full is None else full, pellets.DEFAULT_EMPTY if empty is None else empty)

    def hopper_level(self) -> float | None:
        distance = self.hopper_distance()
        return None if distance is None else pellets.level(distance, *self.hopper_bounds())

    def hopper_rates(self) -> dict:
        return pellets.consumption(self.state["hopper_drops"], float(self.options[O_HOPPER_KG]), *self.hopper_bounds())

    def stock_kg(self) -> float | None:
        """Pellets in the hopper, from the level and the capacity."""
        level = self.hopper_level()
        return None if level is None else level / 100 * float(self.options[O_HOPPER_KG])

    def night_need(self) -> float:
        """Pellets needed from night start to day start: the last whole night, at least the longest
        pre-heat at its starting power, + 20 %."""
        o = self.options
        preheat = 0.0
        if o[O_PREHEAT]:
            preheat = o[O_PREHEAT_MAX] / 60 * self.kg_rate(self.preheat_plan()[0] or 1)
        return max(self.state["last_night_kg"] or 0.0, preheat) * pellets.NIGHT_MARGIN

    def _track_night(self, now: datetime) -> None:
        """Auto: counts the pellets of each night; at night start, alerts when they will not last
        until the morning."""
        o = self.options
        night = self.enabled and self.preset == AUTO and self.planning(now).night
        since = self.state["night_from"]
        if not night and self.enabled and self.preset == AUTO:
            self._day_seen = now
        if night and since is None:
            # A whole night only when its start is seen (day just before, NovaLink in Auto)
            self.state["night_whole"] = self._day_seen is not None and now - self._day_seen <= timedelta(minutes=15)
            self.state["night_from"], self.state["night_kg"] = now, 0.0
            stock = self.stock_kg()
            need = self.night_need()
            if o[O_NIGHT_PELLETS] and stock is not None and stock < need:
                self._alert("night_pellets", kg=f"{stock:.1f}", need=f"{need:.1f}")
            self._save()
        elif not night and since is not None:
            # A whole night only: counted from its start, and up to the morning
            if self.state["night_whole"] and self.preset == AUTO and self.enabled:
                self.state["last_night_kg"] = round(self.state["night_kg"], 2)
                self._log(f"Pellets: {self.state['night_kg']:.1f} kg burnt last night")
            self.state["night_from"], self.state["night_kg"], self.state["night_whole"] = None, 0.0, False
            self._clear("night_pellets")
            self._save()

    def _watch_hopper(self, now: datetime, code: int | None) -> None:
        """Learns the pellets burnt per power level from the level going down."""
        if self.entity(CONF_PELLET_LEVEL) is None:
            return
        # One reading a minute at most: a value that does not change is not reported again
        distance = self.hopper_distance()
        fresh = distance is not None and (self._hopper_seen is None or now - self._hopper_seen >= timedelta(seconds=50))
        if fresh:
            self._hopper_seen = now
        # A steady burn: one power level, working, not modulating with TERM
        power = self.power_level()
        steady = code in (WORK, BRAZIER_CLEANING) and power is not None and self.regulating() is not True
        segment = self._hopper_segment
        if segment is not None and (
            not steady
            or segment["power"] != power
            or now - segment["samples"][0][0] >= timedelta(minutes=pellets.SEGMENT_MAX)
        ):
            self._end_hopper_segment()
            segment = None
        if steady and fresh:
            if segment is None:
                self._hopper_segment = segment = {"power": power, "samples": []}
            segment["samples"].append((now, distance))

    def _end_hopper_segment(self) -> None:
        segment, self._hopper_segment = self._hopper_segment, None
        drop = pellets.segment_drop(segment["samples"]) if segment else None
        if drop is None:
            return
        key = str(segment["power"])
        drops = self.state["hopper_drops"]
        if not pellets.plausible(drops.get(key, []), drop):
            self._log(f"Pellets: power {key}, {drop * 100:.2f} cm/h left out (far from the usual)")
            return
        self.state["hopper_drops"] = {**drops, key: pellets.keep(drops.get(key, []), drop)}
        self._log(f"Pellets: power {key} lowers the level by {drop * 100:.2f} cm/h")
        self._save()

    async def async_set_hopper(self, which: str) -> None:
        """The hopper is full / empty now: the current distance becomes 100 % / 0 %."""
        distance = self.hopper_distance()
        if distance is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_pellet_level")
        full, empty = self.hopper_bounds()
        full, empty = (distance, empty) if which == "full" else (full, distance)
        if empty - full < pellets.MIN_SPAN:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="pellet_level_span")
        self.state["hopper_full"], self.state["hopper_empty"] = round(full, 3), round(empty, 3)
        self._end_hopper_segment()  # the lid was opened: a new measure starts
        self._log(f"Pellets: hopper {which} at {distance * 100:.1f} cm")
        self._save()
        await self.async_evaluate()
