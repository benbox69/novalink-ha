"""NovaLink sensors: daily use first, the rest as diagnostics."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfEnergy,
    UnitOfMass,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import NovaLinkConfigEntry, pellets
from .const import CONF_PELLET_LEVEL, O_PELLET_KWH
from .entity import NovaLinkEntity

# Entities are updated by the controller, never polled
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: NovaLinkConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [
            ActiveTarget(c),
            Ignitions(c),
            HeatingRate(c),
            EepromWrites(c),
            PelletsToday(c),
            PelletsTotal(c),
            PelletEnergy(c),
            BurningHours(c, "hours_since_cleaning", "hours_cleaning", "cleaning_interval"),
            BurningHours(c, "hours_since_service", "hours_service", "service_interval"),
        ]
    )
    if c.entity(CONF_PELLET_LEVEL) is not None:
        async_add_entities([PelletLevel(c)])


class ActiveTarget(NovaLinkEntity, SensorEntity):
    _attr_translation_key = "active_target"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    def __init__(self, controller) -> None:
        super().__init__(controller, "active_target")

    @property
    def native_value(self) -> float | None:
        return self.controller.decision.target


class Ignitions(NovaLinkEntity, SensorEntity):
    _attr_translation_key = "ignitions_today"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, controller) -> None:
        super().__init__(controller, "ignitions_today")

    @property
    def native_value(self) -> int:
        return self.controller.state["ignitions_today"]

    @property
    def extra_state_attributes(self) -> dict:
        return {"total": self.controller.state["ignitions_total"]}


class HeatingRate(NovaLinkEntity, SensorEntity):
    _attr_translation_key = "heating_rate"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "°C/h"
    _attr_suggested_display_precision = 1

    def __init__(self, controller) -> None:
        super().__init__(controller, "heating_rate")

    @property
    def native_value(self) -> float:
        return self.controller.heating_rate()

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "average": self.controller.state["heating_rate"],
            "learnt_cycles": len(self.controller.state["rate_history"]),
            "outdoor_temperature": self.controller.outdoor(),
            "power_rates": self.controller.power_rates(),
            "measures": {k: len(v) for k, v in sorted(self.controller.state["level_measures"].items())},
            "heat_loss": round(self.controller.heat_loss(), 3),
            "rest_measures": len(self.controller.state["rest_measures"]),
        }


class EepromWrites(NovaLinkEntity, SensorEntity):
    _attr_translation_key = "eeprom_writes_today"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, controller) -> None:
        super().__init__(controller, "eeprom_writes_today")

    @property
    def native_value(self) -> int:
        return self.controller.state["eeprom_today"]

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "total": self.controller.state["eeprom_total"],
            "daily_budget": int(self.controller.options["max_eeprom_writes"]),
        }


class PelletsToday(NovaLinkEntity, SensorEntity):
    _attr_translation_key = "pellets_today"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 1

    def __init__(self, controller) -> None:
        super().__init__(controller, "pellets_today")

    @property
    def native_value(self) -> float:
        return round(self.controller.state["pellets_today"], 2)

    @property
    def extra_state_attributes(self) -> dict:
        c = self.controller
        stock = c.stock_kg()
        rate = c.pellet_rate()
        return {
            "total_kg": round(c.state["pellets_total"], 1),
            "burning_rate_kg_h": rate,
            "stock_kg": None if stock is None else round(stock, 1),
            "hours_left": round(stock / rate, 1) if stock is not None and rate > 0 else None,
            "last_night_kg": c.state["last_night_kg"],
            "night_need_kg": round(c.night_need(), 1),
        }


class PelletsTotal(NovaLinkEntity, SensorEntity):
    """Pellets burnt since NovaLink was installed: never reset, for the statistics."""

    _attr_translation_key = "pellets_total"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 1

    def __init__(self, controller) -> None:
        super().__init__(controller, "pellets_total")

    @property
    def native_value(self) -> float:
        return round(self.controller.state["pellets_total"], 2)


class PelletEnergy(NovaLinkEntity, SensorEntity):
    """Energy of the pellets burnt, for the energy dashboard (gas or other sources)."""

    _attr_translation_key = "pellet_energy"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 1

    def __init__(self, controller) -> None:
        super().__init__(controller, "pellet_energy")

    @property
    def native_value(self) -> float:
        c = self.controller
        return round(c.state["pellets_total"] * float(c.options[O_PELLET_KWH]), 2)

    @property
    def extra_state_attributes(self) -> dict:
        return {"kwh_per_kg": float(self.controller.options[O_PELLET_KWH])}


class BurningHours(NovaLinkEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, controller, key: str, state_key: str, interval_key: str) -> None:
        super().__init__(controller, key)
        self._attr_translation_key = key
        self._state_key = state_key
        self._interval_key = interval_key

    @property
    def native_value(self) -> float:
        return round(self.controller.state[self._state_key], 1)

    @property
    def extra_state_attributes(self) -> dict:
        interval = self.controller.options[self._interval_key]
        return {
            "interval_h": interval,
            "due": self.controller.state[self._state_key] >= interval,
        }


class PelletLevel(NovaLinkEntity, SensorEntity):
    """Level of the hopper from the distance sensor, and the consumption learnt from it."""

    _attr_translation_key = "pellet_level"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def __init__(self, controller) -> None:
        super().__init__(controller, "pellet_level")

    @property
    def native_value(self) -> float | None:
        level = self.controller.hopper_level()
        return None if level is None else round(level, 1)

    @property
    def extra_state_attributes(self) -> dict:
        c = self.controller
        full, empty = c.hopper_bounds()
        rates = c.hopper_rates()
        stock = c.stock_kg()
        distance = c.hopper_distance()
        return {
            "distance_cm": None if distance is None else round(distance * 100, 1),
            "full_cm": round(full * 100, 1),
            "empty_cm": round(empty * 100, 1),
            "calibrated": c.state["hopper_full"] is not None and c.state["hopper_empty"] is not None,
            "stock_kg": None if stock is None else round(stock, 1),
            "capacity_kg": float(c.options["hopper_capacity"]),
            "learnt_kg_h": {p: r["kg_h"] for p, r in rates.items()},
            "learnt_percent_h": {p: r["percent_h"] for p, r in rates.items()},
            "extra_kg_h": pellets.extra_per_level(rates),
            "measures": {p: r["measures"] for p, r in rates.items()},
        }
