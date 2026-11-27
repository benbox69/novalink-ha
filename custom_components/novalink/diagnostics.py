"""Diagnostics: what NovaLink knows and decided. The entities that name people (presence,
notifications) are redacted."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import NovaLinkConfigEntry
from .const import CONF_PRESENCE, O_NOTIFY

TO_REDACT = {CONF_PRESENCE, O_NOTIFY}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: NovaLinkConfigEntry) -> dict[str, Any]:
    c = entry.runtime_data
    return {
        "options": async_redact_data(c.options, TO_REDACT),
        "entities": async_redact_data(
            {
                key: {"entity_id": value, "state": getattr(hass.states.get(value), "state", None)}
                for key, value in c.entities.items()
                if isinstance(value, str)
            },
            TO_REDACT,
        ),
        "windows": list(c.entities["windows"]),
        "stove": {
            "code": c.stove_code(),
            "state": c.state_text(),
            "temperature": c.temperature(),
            "power": c.power_level(),
            "power_range": c.power_range(),
            "room_rise": c.rise,
            "needed_rise": c.needed,
            "power_rates": c.power_rates(),
            "heat_loss": c.heat_loss(),
            "weak_fire": c.weak_fire,
            "ignition_blocked": c.ignition_blocked,
        },
        "decision": asdict(c.decision),
        "memory": c.state,
    }
