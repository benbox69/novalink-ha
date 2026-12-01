"""Writes to the stove: on / off, setpoint, power level and TERM contact, within the EEPROM budget."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

import voluptuous as vol
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_call_later,
)

from ..const import (
    BRAZIER_CLEANING,
    COMMAND_COOLDOWN,
    CONF_POWER,
    CONF_SETPOINT,
    CONF_SWITCH,
    CONF_TEMPERATURE,
    CONF_TERM,
    HYSTERESIS_PRESETS,
    IGNITION,
    MANUAL,
    O_ADAPTIVE_POWER,
    O_MAX_POWER,
    O_MAX_TEMPERATURE,
    O_MAX_WRITES,
    O_POWER_STEP,
    O_PREFERRED_POWER,
    O_QUIET_NIGHT,
    O_QUIET_NIGHT_POWER,
    O_REACH,
    SERVICE_TIMEOUT,
    SETTLE,
    TERM_COOLDOWN,
    WORK,
    WRITE_COOLDOWN,
)
from ..logic import (
    Decision,
    Inputs,
    adapt_power,
    cycle_power,
    preheat_power,
    quiet_night_power,
)
from .util import float_state, fmt

_LOGGER = logging.getLogger(__package__)


class ActuatorsMixin:
    """Part of StoveController."""

    def _settled(self, key: str, value: float, now: datetime) -> bool:
        """True once the wanted value has been stable for a while (several taps on +/- cost a
        single EEPROM write)."""
        pending = self._pending.get(key)
        if pending is None or pending[0] != value:
            self._pending[key] = (value, now)
            if self._settle_unsub is not None:
                self._settle_unsub()
            self._settle_unsub = async_call_later(self.hass, SETTLE + 1, self._on_settled)
            return False
        return (now - pending[1]).total_seconds() >= SETTLE

    async def _handle_setpoint(self, d: Decision, now: datetime) -> None:
        if d.setpoint is None or (
            self._settled(CONF_SETPOINT, d.setpoint, now)
            and await self._write(CONF_SETPOINT, d.setpoint, now, f"stove setpoint → {d.setpoint} °C")
        ):
            self._pending.pop(CONF_SETPOINT, None)

    async def _on_settled(self, _now: datetime) -> None:
        self._settle_unsub = None
        await self.async_evaluate()

    async def _handle_regulation(self, d: Decision, now: datetime, code: int | None) -> None:
        """TERM contact: never toggled more than once per cooldown."""
        regulating = self.regulating()
        if d.regulate is None or regulating is None or d.regulate == regulating:
            return
        if self._last_regulation is not None and ((now - self._last_regulation).total_seconds() < TERM_COOLDOWN):
            return
        self._last_regulation = now
        entity_id = self.entity(CONF_TERM)
        service = "turn_off" if d.regulate else "turn_on"
        if not await self._call(entity_id.split(".")[0], service, {"entity_id": entity_id}):
            return
        # The rise measure of the adaptive power restarts from here
        self._rate_mark = None
        if not d.regulate and code in (WORK, BRAZIER_CLEANING):
            self.state["working_since"] = now
            self._save()
        if d.regulate:
            why = "no heat demand" if d.target is None else f"target {fmt(d.target)} °C reached"
            self._log(f"Modulation ({d.status}: {why})")
        else:
            why = f"below {fmt(d.work_below)} °C" if d.work_below is not None else "full work until the stop threshold"
            self._log(f"Work ({d.status}: {why})")

    async def _handle_power(self, d: Decision, now: datetime, temperature: float | None) -> None:
        o = self.options
        if not self.entity(CONF_POWER):
            return
        night = o[O_QUIET_NIGHT] and self.planning(now).night
        current = self.power_level()

        if self.preset == MANUAL:
            # The power is the user's choice: no adaptive power, no quiet night cap
            wanted = self.state["manual_power"]
            if not self.enabled or wanted is None or current is None or wanted == current:
                self._pending.pop(CONF_POWER, None)
            elif self._settled(CONF_POWER, wanted, now):
                await self._write(CONF_POWER, wanted, now, f"power {current} → {wanted} (manual)")
            return
        self._pending.pop(CONF_POWER, None)
        if self.state["cycle_power"] is not None and d.action != "on" and self.stove_code() not in (*IGNITION, None):
            self.state["cycle_power"] = None
            self._save()
        before = self.state["power_before_manual"]
        if before is not None and self.enabled and current is not None:
            # Out of Manual: back to the power used before it (within the quiet night)
            level = min(before, int(o[O_QUIET_NIGHT_POWER])) if night else before
            if level == current or await self._write(
                CONF_POWER, level, now, f"power {current} → {level} (end of manual)"
            ):
                if level != before and not o[O_ADAPTIVE_POWER]:
                    self.state["saved_power"] = before  # restored in the morning
                self.state["power_before_manual"] = None
                self._save()
            return

        if not o[O_ADAPTIVE_POWER]:
            write, saved = quiet_night_power(
                night, self.enabled, int(o[O_QUIET_NIGHT_POWER]), current, self.state["saved_power"]
            )
            if saved != self.state["saved_power"]:
                self.state["saved_power"] = saved
                self._save()
            if write is not None:
                await self._write(CONF_POWER, write, now, f"power {current} → {write} (quiet night)")
            return

        if not self.enabled:
            return
        maximum = min(int(o[O_MAX_POWER]), self.power_range()[1])
        if d.status == "preheat" and d.preheat_until is not None and current is not None:
            await self._handle_preheat_power(d, now, temperature, current)
            return
        if self.regulating():
            # The stove modulates on its own: only the quiet night cap applies
            current_cap = min(maximum, int(o[O_QUIET_NIGHT_POWER])) if night else maximum
            if current is not None and current > current_cap:
                await self._write(CONF_POWER, current_cap, now, f"power {current} → {current_cap} (quiet night)")
            return
        if night:
            maximum = min(maximum, int(o[O_QUIET_NIGHT_POWER]))
        if (
            self.preset in HYSTERESIS_PRESETS
            and current is not None
            and (d.action == "on" or self.stove_code() in IGNITION)
        ):
            # A new cycle does not keep the power the former one ended with: the lowest level known
            # to be there in time, the preferred one until that is learnt. Chosen once per ignition.
            goal = self._goal(d)
            if goal is None or temperature is None:
                return
            if self.state["cycle_power"] is None:
                needed = (goal - temperature) / o[O_REACH]
                estimates = self.estimated_rates(goal, maximum)
                self.state["cycle_power"] = cycle_power(
                    needed,
                    int(o[O_PREFERRED_POWER]),
                    maximum,
                    estimates,
                    self._highest_known(),
                )
                self._log(
                    f"Power {self.state['cycle_power']} chosen: {fmt(round(goal - temperature, 1))} °C in "
                    f"{fmt(o[O_REACH])} h, {needed:.1f} °C/h needed, "
                    f"{estimates.get(self.state['cycle_power'], 0):.1f} expected"
                )
                self._save()
            best = min(self.state["cycle_power"], maximum)
            if best != current and await self._write(CONF_POWER, best, now, f"power {current} → {best} (new cycle)"):
                self.state["power_changed"] = now
                self._save()
            return
        goal = self._goal(d)
        new = adapt_power(
            now=now,
            current=current,
            preferred=int(o[O_PREFERRED_POWER]),
            maximum=maximum,
            working_since=self.state["working_since"],
            last_change=self.state["power_changed"],
            step_minutes=o[O_POWER_STEP],
            temperature=temperature,
            goal=goal,
            rise_rate=self.rise,
            needed=self.needed,
            weak_fire=self.weak_fire or self.near_limit(),
            lower_at_goal=self.preset not in HYSTERESIS_PRESETS,
            settle_at=d.target if d.status == "auto_day" else None,
        )
        if new is None or new == current:
            return
        if new > (current or 0):
            why = f"room rising {self.rise:.1f} °C/h, {self.needed:.1f} needed to be at {fmt(goal)} °C in time"
        elif current is not None and current > maximum:
            why = "quiet night" if night else "maximum power"
        elif d.status == "auto_day" and temperature is not None and d.target is not None and temperature >= d.target:
            why = f"{fmt(d.target)} °C reached, on gently to {fmt(goal)} °C"
        else:
            why = f"{fmt(goal)} °C reached"
        if await self._write(CONF_POWER, new, now, f"power {current} → {new} ({why})"):
            self.state["power_changed"] = now
            self._save()

    async def _handle_preheat_power(self, d: Decision, now: datetime, temperature: float | None, current: int) -> None:
        """Pre-heat: the power of the strategy, then one level at a time as long as the room is late."""
        start, maximum = self.preheat_plan()[:2]
        if temperature is None or start is None:
            return
        o = self.options
        missing = d.target - temperature
        hours_left = (d.preheat_until - now).total_seconds() / 3600
        working = self.state["working_since"]
        plan = d.preheat_until.isoformat()
        new, why = None, ""
        # The power of the strategy at the start, also when the pre-heat begins on a stove already
        # burning for the night (December 1: chained at 05:48, left at power 2 instead of 3)
        if self.state["preheat_planned"] != plan and missing > 0 and (working is None or current < start):
            new = start
            why = f"pre-heat: {missing:.1f} °C in {hours_left:.1f} h"
            if current == new:
                self.state["preheat_planned"] = plan
                self._save()
        elif working is not None:
            step = timedelta(minutes=o[O_POWER_STEP])
            changed = self.state["power_changed"]
            # Target reached before the day: the preferred power until then, at once (November 26: 20 °C
            # at 06:14, then 21.5 °C at 07:30 at power 3)
            floor = min(max(int(o[O_PREFERRED_POWER]), self.power_range()[0]), maximum)
            if missing <= 0 and current > floor:
                new = preheat_power(missing, hours_left, self.rise, current, maximum, floor)
                why = f"pre-heat: {fmt(d.target)} °C reached {hours_left:.1f} h early"
            elif current > maximum or (now - working >= step and (changed is None or now - changed >= step)):
                new = preheat_power(
                    missing, hours_left, None if self.weak_fire or self.near_limit() else self.rise, current, maximum
                )
                if new is not None and self.rise is not None:
                    why = f"pre-heat: rising {self.rise:.1f} °C/h, {missing / max(hours_left, 0.25):.1f} needed"
        if new is None or new == current:
            return
        if await self._write(CONF_POWER, new, now, f"power {current} → {new} ({why or 'pre-heat maximum'})"):
            self.state["power_changed"] = now
            self.state["preheat_planned"] = plan
            self._save()

    async def _write(self, key: str, value: float, now: datetime, what: str) -> bool:
        """Writes a stove value (EEPROM): changed values only, at most once a minute per
        entity, less and less often for a value the stove does not keep, within the budget."""
        entity_id = self.entity(key)
        current = float_state(self.hass, entity_id)
        if not entity_id or current is None:
            return False
        low, high = self._limits(key, value, value)
        value = min(max(value, low), high)  # what this stove accepts
        if current == value:
            return False
        attempts = 1
        if (last := self._last_writes.get(entity_id)) is not None:
            when, written, count = last
            # Same value again: the stove did not keep it (or someone else changed it back).
            # Try again after 1 min, 10 min, then every hour.
            attempts = count + 1 if written == value else 1
            wait = min(WRITE_COOLDOWN * 10 ** (attempts - 2), 3600) if attempts > 1 else WRITE_COOLDOWN
            if (now - when).total_seconds() < wait:
                return False
            if (now - when).total_seconds() > 6 * 3600:
                attempts = 1
        if self.state["eeprom_today"] >= self.options[O_MAX_WRITES]:
            if not self._budget_warned:
                self._budget_warned = True
                self._log(f"EEPROM budget reached ({self.state['eeprom_today']} writes today): {what} skipped")
                self._alert("eeprom_budget", count=self.state["eeprom_today"])
            return False
        self._last_writes[entity_id] = (now, value, attempts)
        if not await self._call(entity_id.split(".")[0], "set_value", {"entity_id": entity_id, "value": value}):
            return False
        self.state["eeprom_today"] += 1
        self.state["eeprom_total"] += 1
        self._save()
        self._log(f"EEPROM write: {what}")
        return True

    async def _command(self, d: Decision, i: Inputs, now: datetime) -> None:
        service = "turn_on" if d.action == "on" else "turn_off"
        # Turned off by the user while it lights: no need to wait after the ignition command, but a
        # tap corrected at once changes nothing
        cut = service == "turn_off" and i.state in IGNITION
        if cut and not i.stop_cycle and not self._settled(CONF_SWITCH, 0, now):
            return
        asked = service == "turn_off" and (cut or i.stop_cycle)
        if (
            self._last_command is not None
            and not (asked and self._last_service == "turn_on")
            and ((now - self._last_command).total_seconds() < COMMAND_COOLDOWN)
        ):
            return
        self._last_command, self._last_service = now, service
        switch = self.entity(CONF_SWITCH)
        if not await self._call(switch.split(".")[0], service, {"entity_id": switch}):
            return
        if d.action == "on":
            self.state["lit_on_probe"] = self.on_room_sensor and self.temperature_source() != self.entity(
                CONF_TEMPERATURE
            )
            self._save()
            why = f"{i.temperature} °C ≤ {d.low} °C" if d.low is not None else f"target {d.target} °C"
            self._log(f"Ignition ({d.status}: {why})")
        else:
            if d.status == "too_hot":
                why = f"{i.hottest} °C ≥ {fmt(i.options[O_MAX_TEMPERATURE])} °C, safety limit"
            elif i.stop_cycle:
                why = "cycle ended by the user"
            elif i.false_start and d.high is not None and i.temperature < d.high:
                why = f"lit while the room sensor was lost, the room is at {i.temperature} °C"
            else:
                why = f"{i.temperature} °C ≥ {d.high} °C" if d.high is not None else "turned off"
            self._log(f"Stop ({d.status}: {why})")

    async def _call(self, domain: str, service: str, data: dict) -> bool:
        """True when the service call went through; never blocks the regulation for long."""
        try:
            async with asyncio.timeout(SERVICE_TIMEOUT):
                await self.hass.services.async_call(domain, service, data, blocking=True)
        except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
            _LOGGER.warning("%s.%s %s failed: %s", domain, service, data, err or type(err).__name__)
            return False
        return True
