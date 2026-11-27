"""Buttons: stop this cycle, hopper full / empty, cleaning done, service done."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import NovaLinkConfigEntry
from .const import CONF_PELLET_LEVEL
from .entity import NovaLinkEntity

# Entities are updated by the controller, never polled
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: NovaLinkConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [StopCycle(c), ResetHours(c, "cleaning_done", "hours_cleaning"), ResetHours(c, "service_done", "hours_service")]
    )
    if c.entity(CONF_PELLET_LEVEL) is not None:
        async_add_entities([HopperMark(c, "full"), HopperMark(c, "empty")])


class StopCycle(NovaLinkEntity, ButtonEntity):
    _attr_translation_key = "stop_cycle"

    def __init__(self, controller) -> None:
        super().__init__(controller, "stop_cycle")

    async def async_press(self) -> None:
        await self.controller.async_stop_cycle()


class ResetHours(NovaLinkEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, controller, key: str, state_key: str) -> None:
        super().__init__(controller, key)
        self._attr_translation_key = key
        self._state_key = state_key

    async def async_press(self) -> None:
        await self.controller.async_reset_hours(self._state_key)


class HopperMark(NovaLinkEntity, ButtonEntity):
    """The hopper is full / empty now: calibrates the pellet level."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, controller, which: str) -> None:
        super().__init__(controller, f"hopper_{which}")
        self._attr_translation_key = f"hopper_{which}"
        self._which = which

    async def async_press(self) -> None:
        await self.controller.async_set_hopper(self._which)
