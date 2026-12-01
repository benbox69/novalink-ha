"""What the controller remembers across restarts (its Store), with the defaults."""

from __future__ import annotations

from typing import Any

from ..const import DEFAULT_HEATING_RATE, ECO

INITIAL_STATE: dict[str, Any] = {
    "enabled": True,
    "preset": ECO,
    "boost_until": None,
    "preset_before_boost": None,
    "auto_away_active": False,
    "preset_before_away": None,
    "preheat_until": None,
    "last_off": None,
    "heating_rate": DEFAULT_HEATING_RATE,
    "ignitions_today": 0,
    "ignitions_total": 0,
    "failed_ignitions": 0,
    "lit_on_probe": False,  # NovaLink lit the stove while the room sensor was lost
    "short_stops": 0,  # ignitions cut early without alarm, forgiven once
    "eeprom_today": 0,
    "eeprom_total": 0,
    "day": None,
    "saved_power": None,
    "cycle": None,
    "working_since": None,
    "burning_since": None,
    "power_changed": None,
    "manual_target": None,
    "override": None,
    "manual_power": None,
    "power_before_manual": None,
    "rate_history": [],
    "rate_sensor": None,
    "reports": [],  # real reports of the room sensor: [time, °C]
    "level_measures": {},  # while working, per power level: {"1": [[°C/h, room - outdoor], ...]}
    "rest_measures": [],  # while resting: [[°C/h, room - outdoor], ...]
    "smoke_levels": {},  # usual smoke - room difference per power level
    "reach_goal": None,  # goal of the current cycle and since when
    "reach_since": None,
    "cycle_power": None,  # power chosen for the ignition in progress
    "preheat_planned": None,
    "preheat_run": None,  # pre-heat being measured: start, room, target, base rise, ignition, power
    "preheat_ratios": [],  # measured / expected rise of the last pre-heats
    "pellets_today": 0.0,
    "pellets_total": 0.0,
    "energy_total": None,  # kWh of the pellets burnt, each kg at the energy set when it burnt (None: not started)
    "night_from": None,  # Auto: night being counted since (None: day)
    "night_kg": 0.0,  # pellets burnt since then
    "night_whole": False,  # the night start was seen: a whole night is being counted
    "last_night_kg": None,  # pellets burnt during the last whole night
    "hopper_full": None,  # distance to the pellets when full / empty (m); None: default
    "hopper_empty": None,
    "hopper_drops": {},  # distance growth per power level while working: {"3": [m/h, ...]}
    "hours_cleaning": 0.0,
    "hours_service": 0.0,
    "alerts": {},
}
# Kept as ISO strings in the Store
DATETIMES = (
    "night_from",
    "boost_until",
    "preheat_until",
    "last_off",
    "working_since",
    "burning_since",
    "power_changed",
    "reach_since",
)
