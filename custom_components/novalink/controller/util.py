"""Small helpers of the controller."""

from __future__ import annotations

import math

from homeassistant.core import HomeAssistant


def float_state(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """State of an entity as a finite number; None when missing, unknown or not a number."""
    if not entity_id or (state := hass.states.get(entity_id)) is None:
        return None
    try:
        value = float(state.state)
    except TypeError, ValueError:
        return None
    return value if math.isfinite(value) else None


def fmt(value: float) -> str:
    """A number for the logbook and the alerts: 21.0 -> "21", 20.5 -> "20.5"."""
    return f"{value:g}"
