"""NovaLink thermostat: on/off + presets."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import NovaLinkConfigEntry
from .const import (
    AUTO,
    BOOST,
    BRAZIER_CLEANING,
    CONF_POWER,
    FINAL_CLEANING,
    IGNITION,
    MANUAL,
    OFF,
    PRESETS,
    STANDBY,
    STOVE_REGULATED,
    WORK,
)
from .entity import NovaLinkEntity

# HA 2026.11 renamed the temperature properties to native_* (old names removed in 2027.11)
_NATIVE = hasattr(ClimateEntity, "native_target_temperature")


# Entities are updated by the controller, never polled
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: NovaLinkConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([NovaLinkClimate(entry.runtime_data)])


class NovaLinkClimate(NovaLinkEntity, ClimateEntity):
    _attr_name = None
    _attr_translation_key = "stove"
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_preset_modes = PRESETS
    if _NATIVE:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = 5
    _attr_max_temp = 30
    # Change all the time, or are in other entities: no use in the history
    _unrecorded_attributes = frozenset(
        {
            "room_rise",
            "heating_rate",
            "ignitions_today",
            "temperature_source",
            "min_off_until",
            "min_burn_until",
            "preheat_until",
            "period_until",
            "power_rates",
            "boost_until",
        }
    )

    def __init__(self, controller) -> None:
        super().__init__(controller, "thermostat")

    @property
    def supported_features(self) -> ClimateEntityFeature:
        """The power (fan modes) is offered in Manual only: elsewhere NovaLink decides."""
        features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        )
        if self.controller.preset == MANUAL and self.controller.entity(CONF_POWER):
            features |= ClimateEntityFeature.FAN_MODE
        return features

    @property
    def fan_modes(self) -> list[str]:
        """The stove has no fan setting: these are its power levels."""
        low, high = self.controller.power_range()
        return [str(level) for level in range(low, high + 1)]

    @property
    def fan_mode(self) -> str | None:
        """Power chosen in Manual."""
        level = self.controller.state["manual_power"]
        if level is None:
            level = self.controller.power_level()
        return None if level is None else str(level)

    @property
    def hvac_mode(self) -> HVACMode:
        return HVACMode.HEAT if self.controller.enabled else HVACMode.OFF

    @property
    def hvac_action(self) -> HVACAction | None:
        code = self.controller.stove_code()
        if code is None:
            return None
        if code in IGNITION:
            return HVACAction.PREHEATING
        if code == WORK:
            return HVACAction.HEATING
        if code in (BRAZIER_CLEANING, FINAL_CLEANING, STANDBY):
            return HVACAction.IDLE
        if code == OFF:
            return HVACAction.IDLE if self.controller.enabled else HVACAction.OFF
        return HVACAction.OFF  # alarms

    @property
    def preset_mode(self) -> str:
        return self.controller.preset

    @property
    def native_current_temperature(self) -> float | None:
        return self.controller.temperature()

    @property
    def native_target_temperature(self) -> float | None:
        return self.controller.decision.target

    if not _NATIVE:
        current_temperature = native_current_temperature
        target_temperature = native_target_temperature

    @property
    def target_temperature_step(self) -> float:
        # The stove only knows whole degrees when it regulates on its own
        alone = self.controller.preset in STOVE_REGULATED and not self.controller.entity("term_switch")
        return 1.0 if alone else 0.5

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d, state = self.controller.decision, self.controller.state
        attrs: dict[str, Any] = {
            "status": d.status,
            "ignition_threshold": d.low,
            "stop_threshold": d.high,
            "heating_rate": state["heating_rate"],
            "ignitions_today": state["ignitions_today"],
            "temperature_source": self.controller.temperature_source(),
            "room_rise": None if self.controller.rise is None else round(self.controller.rise, 2),
            "needed_rise": None if self.controller.needed is None else round(self.controller.needed, 2),
            "weak_fire": self.controller.weak_fire,
        }
        if d.status == "window":
            attrs["window_open"] = True
        if self.controller.entity("term_switch"):
            attrs["regulating"] = self.controller.regulating()
            attrs["work_threshold"] = d.work_below
        if self.controller.preset == AUTO:
            attrs["period"] = d.period
            attrs["period_until"] = d.period_until
            attrs["power_rates"] = self.controller.power_rates()
            attrs["day_start"] = self.controller.options["day_start"]
            attrs["night_start"] = self.controller.options["night_start"]
            if (schedule := self.controller.entity("day_schedule")) is not None:
                attrs["day_schedule"] = schedule
            attrs["preheat_until"] = d.preheat_until
            attrs["preheat_start"] = d.preheat_start
            attrs["preheat_strategy"] = self.controller.options["preheat_strategy"]
            plan = self.controller.preheat_plan()
            attrs["preheat_power"], attrs["preheat_max_power"], attrs["preheat_rate"] = plan[:3]
            attrs["preheat_correction"] = round(self.controller.preheat_factor(), 2)
            attrs["preheats_measured"] = len(state["preheat_ratios"])
        attrs["preset_target"] = d.preset_target
        attrs["target_temporary"] = bool(state["override"])
        if self.controller.preset == BOOST:
            attrs["boost_until"] = state["boost_until"]
        if self.controller.ignition_blocked:
            attrs["ignition_blocked"] = True
        if state["auto_away_active"]:
            attrs["auto_away"] = True
        if d.burn_until is not None:
            attrs["min_burn_until"] = d.burn_until
        if d.rest_until is not None:
            attrs["min_off_until"] = d.rest_until
        return attrs

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        await self.controller.async_set_enabled(hvac_mode == HVACMode.HEAT)

    async def async_turn_on(self) -> None:
        await self.controller.async_set_enabled(True)

    async def async_turn_off(self) -> None:
        await self.controller.async_set_enabled(False)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self.controller.async_set_preset(preset_mode)

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        await self.controller.async_set_manual_power(int(fan_mode))

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is not None:
            await self.controller.async_set_target(temperature)
