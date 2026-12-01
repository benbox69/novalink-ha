"""Finds the stove entities published by a NovaLink board (or a similar ESPHome device)."""

from __future__ import annotations

from collections import defaultdict

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_POWER,
    CONF_SETPOINT,
    CONF_STATE,
    CONF_SWITCH,
    CONF_TEMPERATURE,
    DOMAIN,
    EXCLUSIVE_ENTITY_KEYS,
)

# Entity names by order of preference: NovaLink firmwares, the example of the ESPHome `micronova` component,
# then French labels. The domain of the state: a sensor (code) or a text sensor (sensor domain too)
NAMES: dict[str, tuple[str, tuple[str, ...]]] = {
    CONF_SWITCH: ("switch", ("stove", "stove on/off", "stove on-off switch", "poêle marche-arrêt")),
    CONF_TEMPERATURE: ("sensor", ("room temperature", "température ambiante")),
    CONF_STATE: (
        "sensor",
        ("stove state (code)", "stove state", "stove status", "état du poêle (code)", "état du poêle"),
    ),
    CONF_SETPOINT: ("number", ("thermostat setpoint", "thermostat temperature", "consigne thermostat")),
    CONF_POWER: ("number", ("power level", "niveau de puissance", "puissance")),
}


def used_entities(hass: HomeAssistant, except_entry: str | None = None) -> set[str]:
    """Entities of the stoves already driven by NovaLink."""
    used: set[str] = set()
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.entry_id != except_entry:
            values = {**entry.data, **entry.options}
            used |= {values[key] for key in EXCLUSIVE_ENTITY_KEYS if values.get(key)}
    return used


def detect_entities(hass: HomeAssistant) -> dict[str, str]:
    """Required entities of the device that provides the most of them; empty without a stove
    switch and a stove state on the same device. Stoves already driven are skipped."""
    used = used_entities(hass)
    devices: dict[str, dict[str, tuple[int, str]]] = defaultdict(dict)
    for entry in er.async_get(hass).entities.values():
        if entry.device_id is None or entry.disabled_by is not None or entry.entity_id in used:
            continue
        name = (entry.original_name or "").strip().lower()
        for key, (domain, names) in NAMES.items():
            if entry.domain != domain or name not in names:
                continue
            rank = names.index(name)
            found = devices[entry.device_id].get(key)
            if found is None or rank < found[0]:
                devices[entry.device_id][key] = (rank, entry.entity_id)
    usable = [d for d in devices.values() if CONF_SWITCH in d and CONF_STATE in d]
    if not usable:
        return {}
    return {key: entity_id for key, (_, entity_id) in max(usable, key=len).items()}
