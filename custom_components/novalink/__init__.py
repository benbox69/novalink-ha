"""NovaLink: Comfort / Eco / Auto / Away / Boost presets for a Micronova pellet stove."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .controller import StoveController

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.CLIMATE, Platform.SENSOR]

# Entities of former versions
REMOVED = ("pellet_stock", "add_bag")

type NovaLinkConfigEntry = ConfigEntry[StoveController]


async def async_setup_entry(hass: HomeAssistant, entry: NovaLinkConfigEntry) -> bool:
    registry = er.async_get(hass)
    for key in REMOVED:
        for domain in ("number", "button"):
            if entity_id := registry.async_get_entity_id(domain, "novalink", f"{entry.entry_id}_{key}"):
                registry.async_remove(entity_id)
    controller = StoveController(hass, entry)
    entry.runtime_data = controller
    await controller.async_load()  # before the entities, which show what was remembered
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await controller.async_start()
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    return True


async def _options_updated(hass: HomeAssistant, entry: NovaLinkConfigEntry) -> None:
    controller = entry.runtime_data
    if controller.entity_config() != controller.entities or entry.title != controller.name:
        # Other stove entities (or another name): start from scratch
        hass.config_entries.async_schedule_reload(entry.entry_id)
        return
    # Settings only (the target changes often from the thermostat card): no reload
    await controller.async_evaluate()


async def async_unload_entry(hass: HomeAssistant, entry: NovaLinkConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_stop()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: NovaLinkConfigEntry) -> None:
    await StoveController(hass, entry).async_forget()
