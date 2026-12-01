"""NovaLink problem sensors: what the alerts say, for automations and dashboards."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import NovaLinkConfigEntry
from .const import ALARMS, CONF_PELLET_LEVEL
from .entity import NovaLinkEntity

# Entities are updated by the controller, never polled
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: NovaLinkConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = entry.runtime_data
    entities = [StoveAlarm(c), MaintenanceDue(c), StoveUnreachable(c)]
    if c.entity(CONF_PELLET_LEVEL) is not None:
        entities.append(LowPellets(c))
    async_add_entities(entities)


class _Problem(NovaLinkEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, controller, key: str) -> None:
        super().__init__(controller, key)
        self._attr_translation_key = key


class StoveAlarm(_Problem):
    """On while the stove is in alarm; the cause read by the board as attributes."""

    def __init__(self, controller) -> None:
        super().__init__(controller, "stove_alarm")

    @property
    def is_on(self) -> bool | None:
        code = self.controller.stove_code()
        return None if code is None else code in ALARMS

    @property
    def extra_state_attributes(self) -> dict:
        if not self.is_on:
            return {}
        cause, display = self.controller.alarm_cause()
        return {"code": self.controller.stove_code(), "cause": cause, "display": display}


class LowPellets(_Problem):
    """On below the low level of the hopper (the low level alert)."""

    def __init__(self, controller) -> None:
        super().__init__(controller, "low_pellets")

    @property
    def is_on(self) -> bool:
        return bool(self.controller.state["alerts"].get("low_level"))

    @property
    def extra_state_attributes(self) -> dict:
        level, stock = self.controller.hopper_level(), self.controller.stock_kg()
        return {
            "level_percent": None if level is None else round(level, 1),
            "stock_kg": None if stock is None else round(stock, 1),
        }


class MaintenanceDue(_Problem):
    """On when the cleaning or the service is due."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, controller) -> None:
        super().__init__(controller, "maintenance_due")

    @property
    def is_on(self) -> bool:
        alerts = self.controller.state["alerts"]
        return bool(alerts.get("cleaning_due") or alerts.get("service_due"))

    @property
    def extra_state_attributes(self) -> dict:
        alerts = self.controller.state["alerts"]
        return {"cleaning_due": bool(alerts.get("cleaning_due")), "service_due": bool(alerts.get("service_due"))}


class StoveUnreachable(_Problem):
    """On once the stove has been unreachable long enough to be alerted (short losses are ignored)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, controller) -> None:
        super().__init__(controller, "stove_unreachable")

    @property
    def is_on(self) -> bool:
        alerts = self.controller.state["alerts"]
        return bool(alerts.get("unreachable") or alerts.get("unknown_state"))
