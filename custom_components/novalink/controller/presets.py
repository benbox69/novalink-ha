"""What the user asks: on / off, presets, targets, manual power, boost, automatic away."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from ..const import (
    AUTO,
    AWAY,
    BOOST,
    CONF_PRESENCE,
    CONF_SETPOINT,
    CONF_TERM,
    DOMAIN,
    ECO,
    FINAL_CLEANING,
    IGNITION,
    MANUAL,
    MAX_STOVE_SETPOINT,
    O_AUTO_AWAY,
    O_AUTO_AWAY_DELAY,
    O_BOOST_DURATION,
    O_COMFORT_TARGET,
    OFF,
    PRESETS,
    RUNNING,
    STOVE_REGULATED,
)
from .util import float_state, fmt


class PresetsMixin:
    """Part of StoveController."""

    # ---- commands from the entities --------------------------------------------------------
    async def async_set_enabled(self, enabled: bool) -> None:
        self.state["enabled"] = enabled
        self._cut = not enabled and self.stove_code() in IGNITION
        if enabled:
            self._allow_ignition()
        else:
            self.state["override"] = None
        self._save()
        await self.async_evaluate()

    async def async_stop_cycle(self) -> None:
        """Ends this heating: the preset stays, the next heating starts as usual. Boost is over."""
        if self.stove_code() not in RUNNING:
            return
        if self.preset == BOOST:
            self._end_boost()
        self._stop_cycle = True
        await self.async_evaluate()

    async def async_set_preset(self, preset: str) -> None:
        """Choosing a preset also turns NovaLink on (one tap from the dashboard)."""
        self._change_preset(preset)
        self._allow_ignition()
        self._cut = False
        self.state["enabled"] = True
        await self.async_evaluate()

    def _change_preset(self, preset: str, automatic: bool = False) -> None:
        previous = self.preset
        if preset == BOOST and previous != BOOST:
            self.state["preset_before_boost"] = previous
            self.state["boost_until"] = dt_util.now() + timedelta(minutes=self.options[O_BOOST_DURATION])
        elif preset != BOOST:
            self.state["boost_until"] = None
        if not automatic:
            self.state["auto_away_active"] = False
        if preset != AUTO:
            self.state["preheat_until"] = None
        if preset == MANUAL and previous != MANUAL:
            # First time: start from what is applied now; later: the last manual choice
            if self.state["manual_target"] is None:
                target = self.decision.target
                self.state["manual_target"] = float(round(self.options[O_COMFORT_TARGET] if target is None else target))
            if self.state["manual_power"] is None:
                self.state["manual_power"] = self.power_level()
            if self.state["power_before_manual"] is None:
                self.state["power_before_manual"] = self.power_level()
        self.state["preset"] = preset
        self.state["override"] = None
        self._save()

    async def async_set_target(self, target: float) -> None:
        """Manual: the target is kept. Other presets: temporary, see `_handle_override`."""
        # The stove only knows whole degrees when it regulates on its own
        if self.preset in STOVE_REGULATED and not self.entity(CONF_TERM):
            target = round(target)
        target = float(target)
        if self.preset == MANUAL:
            self.state["manual_target"] = target
        elif not self.enabled:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="target_while_off",
            )
        elif target == self.decision.preset_target:
            self.state["override"] = None
        else:
            previous = self.state["override"] or {}
            self.state["override"] = {
                "target": target,
                "night": self.decision.period == "night",
                "running": previous.get("running", False),
            }
        self._save()
        await self.async_evaluate()

    async def async_set_manual_power(self, level: int) -> None:
        """Power used in Manual, remembered for next time."""
        self.state["manual_power"] = min(max(int(level), self.power_range()[0]), self.power_range()[1])
        self._save()
        await self.async_evaluate()

    def _adopt_panel_changes(self) -> None:
        """Manual: a power or a setpoint changed on the stove itself becomes the manual choice, instead
        of being written back (November 30: power 5 chosen on the panel, set back to 3 by NovaLink).
        A change NovaLink did not make is the panel's: what NovaLink writes is the manual choice."""
        power, setpoint = self.power_level(), float_state(self.hass, self.entity(CONF_SETPOINT))
        if self.preset == MANUAL and self.enabled:
            if (
                power is not None
                and self._seen_power is not None
                and power != self._seen_power
                and power != self.state["manual_power"]
            ):
                self.state["manual_power"] = power
                self._save()
                self._log(f"Power {power} set on the stove: kept in Manual")
            stove_regulated = not self.entity(CONF_TERM)
            if (
                stove_regulated
                and setpoint is not None
                and self._seen_setpoint is not None
                and setpoint != self._seen_setpoint
                and self.state["manual_target"] is not None
                and setpoint != min(round(self.state["manual_target"]), MAX_STOVE_SETPOINT)
            ):
                self.state["manual_target"] = float(setpoint)
                self._save()
                self._log(f"Setpoint {fmt(setpoint)} °C set on the stove: kept in Manual")
        if power is not None:
            self._seen_power = power
        if setpoint is not None:
            self._seen_setpoint = setpoint

    def _handle_override(self, code: int | None) -> None:
        """The temporary target ends with the heating cycle (also when the end was missed
        while Home Assistant or the stove was offline)."""
        override = self.state["override"]
        if not override:
            return
        if code in RUNNING:
            if not override["running"]:
                self.state["override"] = {**override, "running": True}
                self._save()
        elif code in (OFF, FINAL_CLEANING) and override["running"]:
            self._end_override("end of the cycle")

    def _end_override(self, why: str) -> None:
        self.state["override"] = None
        self._save()
        self._log(f"Temporary target ended ({why})")

    def _handle_boost(self, now: datetime) -> None:
        until = self.state["boost_until"]
        if self.preset == BOOST and until is not None and now >= until:
            self._end_boost()

    def _end_boost(self) -> None:
        back = self.state["preset_before_boost"]
        back = back if back in PRESETS and back != BOOST else ECO
        self._change_preset(back, automatic=True)
        self._log(f"Boost finished, back to {back}")

    def _handle_presence(self, now: datetime) -> None:
        people = self.people_home() if self.options[O_AUTO_AWAY] else None
        if not self.options[O_AUTO_AWAY] or not self.entity(CONF_PRESENCE):
            self._empty_since = None
            self._end_auto_away("automatic away turned off")
            return
        if people is None:
            return
        if people == 0:
            self._empty_since = self._empty_since or now
            delay = timedelta(minutes=self.options[O_AUTO_AWAY_DELAY])
            if self.enabled and self.preset != AWAY and now - self._empty_since >= delay:
                before = self.state["preset_before_boost"] if self.preset == BOOST else self.preset
                self._change_preset(AWAY, automatic=True)
                self.state["preset_before_away"] = before or ECO
                self.state["auto_away_active"] = True
                self._log("Nobody home: switching to away")
        else:
            self._empty_since = None
            self._end_auto_away("someone is home")

    def _end_auto_away(self, why: str) -> None:
        if not self.state["auto_away_active"]:
            return
        self.state["auto_away_active"] = False
        if self.preset == AWAY:
            back = self.state["preset_before_away"] or ECO
            self._change_preset(back, automatic=True)
            self._log(f"Back to {back} ({why})")

    async def async_reset_hours(self, key: str) -> None:
        self.state[key] = 0.0
        self._save()
        await self.async_evaluate()
