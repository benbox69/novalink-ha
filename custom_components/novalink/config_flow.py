"""Setup flow (stove entities) and options (entities + every setting, in sections)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from .const import (
    AUTO,
    COMFORT,
    CONF_DAY_SCHEDULE,
    CONF_FALLBACK_TEMPERATURE,
    CONF_HEARTBEAT,
    CONF_INITIAL_PRESET,
    CONF_OUTDOOR,
    CONF_PELLET_LEVEL,
    CONF_POWER,
    CONF_PRESENCE,
    CONF_SETPOINT,
    CONF_SMOKE,
    CONF_STATE,
    CONF_SWITCH,
    CONF_TEMPERATURE,
    CONF_TERM,
    DEFAULT_OPTIONS,
    DELTA_KEYS,
    DOMAIN,
    ECO,
    ENTITY_KEYS,
    EXCLUSIVE_ENTITY_KEYS,
    LIST_OPTIONS,
    NAME,
    O_ADAPTIVE_POWER,
    O_AUTO_AWAY,
    O_AUTO_AWAY_DELAY,
    O_AWAY_TARGET,
    O_BOOST_DURATION,
    O_BOOST_TARGET,
    O_CLEANING_HOURS,
    O_COMFORT_TARGET,
    O_DAY_START,
    O_DAY_TARGET,
    O_DELTA_ABOVE,
    O_DELTA_BELOW,
    O_ECO_TARGET,
    O_FROZEN,
    O_HOPPER_KG,
    O_HYSTERESIS,
    O_LOW_LEVEL,
    O_MAX_FAILED,
    O_MAX_POWER,
    O_MAX_TEMPERATURE,
    O_MAX_WRITES,
    O_MIN_BURN,
    O_MIN_OFF,
    O_NIGHT_PELLETS,
    O_NIGHT_START,
    O_NIGHT_TARGET,
    O_NOTIFY,
    O_PELLET_KWH,
    O_POWER_STEP,
    O_PREFERRED_POWER,
    O_PREHEAT,
    O_PREHEAT_MAX,
    O_PREHEAT_STRATEGY,
    O_PROBE_MARGIN,
    O_QUIET_NIGHT,
    O_QUIET_NIGHT_POWER,
    O_REACH,
    O_SERVICE_HOURS,
    O_SILENT,
    O_TERM_DELTA,
    O_TERM_SETPOINT,
    O_WINDOW_DELAY,
    O_WINDOWS,
    PREHEAT_STRATEGIES,
    REQUIRED_ENTITY_KEYS,
)
from .detect import detect_entities, used_entities
from .logic import normalize_options, parse_state


def _entity(domain: str | list[str], device_class: str | None = None) -> selector.EntitySelector:
    config = selector.EntitySelectorConfig(domain=domain)
    if device_class:
        config["device_class"] = device_class
    return selector.EntitySelector(config)


def _entities(domain: list[str]) -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=domain, multiple=True))


def _number(low: float, high: float, step: float, unit: str | None = None) -> selector.NumberSelector:
    config = selector.NumberSelectorConfig(min=low, max=high, step=step, mode=selector.NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


ENTITY_FIELDS: list[tuple[str, Any]] = [
    (CONF_SWITCH, _entity(["switch", "input_boolean"])),
    (CONF_TEMPERATURE, _entity("sensor", "temperature")),
    (CONF_FALLBACK_TEMPERATURE, _entity("sensor", "temperature")),
    (CONF_STATE, _entity("sensor")),
    (CONF_SETPOINT, _entity(["number", "input_number"])),
    (CONF_POWER, _entity(["number", "input_number"])),
    (CONF_PRESENCE, _entity(["zone", "person", "group", "binary_sensor"])),
    (CONF_TERM, _entity(["switch", "input_boolean"])),
    (CONF_OUTDOOR, _entity(["sensor"], "temperature")),
    (CONF_SMOKE, _entity(["sensor"], "temperature")),
    (CONF_HEARTBEAT, _entity(["number"])),
    (CONF_PELLET_LEVEL, _entity(["sensor"])),
]

# Options form sections: name -> [(key, selector)]
SECTIONS: dict[str, list[tuple[str, Any]]] = {
    # Every day
    "targets": [
        (O_COMFORT_TARGET, _number(10, 28, 1, "°C")),
        (O_ECO_TARGET, _number(8, 28, 0.5, "°C")),
        (O_DAY_TARGET, _number(8, 28, 0.5, "°C")),
        (O_NIGHT_TARGET, _number(8, 28, 0.5, "°C")),
        (O_AWAY_TARGET, _number(5, 25, 0.5, "°C")),
        (O_BOOST_TARGET, _number(10, 28, 1, "°C")),
    ],
    "schedule": [
        (O_DAY_START, selector.TimeSelector()),
        (O_NIGHT_START, selector.TimeSelector()),
        (CONF_DAY_SCHEDULE, _entity(["schedule", "switch"])),
        (O_PREHEAT, selector.BooleanSelector()),
        (O_PREHEAT_MAX, _number(0, 720, 15, "min")),
        (
            O_PREHEAT_STRATEGY,
            selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=PREHEAT_STRATEGIES,
                    translation_key=O_PREHEAT_STRATEGY,
                )
            ),
        ),
    ],
    "regulation": [
        *[(key, _number(0.5, 5, 0.5, "°C")) for key in DELTA_KEYS],
        (O_PROBE_MARGIN, _number(0, 12, 0.5, "°C")),
        (O_MIN_BURN, _number(0, 240, 5, "min")),
        (O_MIN_OFF, _number(0, 240, 5, "min")),
    ],
    "power": [
        (O_ADAPTIVE_POWER, selector.BooleanSelector()),
        (O_PREFERRED_POWER, _number(0, 9, 1)),
        (O_MAX_POWER, _number(0, 9, 1)),
        (O_POWER_STEP, _number(10, 360, 5, "min")),
        (O_REACH, _number(1, 12, 0.5, "h")),
    ],
    "quiet_night": [
        (O_QUIET_NIGHT, selector.BooleanSelector()),
        (O_QUIET_NIGHT_POWER, _number(0, 9, 1)),
    ],
    "boost_away": [
        (O_BOOST_DURATION, _number(15, 480, 15, "min")),
        (O_AUTO_AWAY, selector.BooleanSelector()),
        (O_AUTO_AWAY_DELAY, _number(0, 240, 5, "min")),
    ],
    # Around the stove
    "safety": [
        (O_MAX_TEMPERATURE, _number(20, 40, 0.5, "°C")),
        (O_SILENT, _number(0, 1440, 30, "min")),
        (O_FROZEN, _number(0, 1440, 30, "min")),
        (O_MAX_FAILED, _number(1, 10, 1)),
    ],
    "windows": [
        (O_WINDOWS, _entities(["binary_sensor", "input_boolean"])),
        (O_WINDOW_DELAY, _number(0, 60, 1, "min")),
    ],
    "pellets": [
        (O_HOPPER_KG, _number(1, 200, 0.5, "kg")),
        (O_PELLET_KWH, _number(3, 6, 0.1, "kWh/kg")),
        (O_LOW_LEVEL, _number(0, 90, 5, "%")),
        (O_NIGHT_PELLETS, selector.BooleanSelector()),
    ],
    "maintenance": [
        (O_CLEANING_HOURS, _number(1, 500, 1, "h")),
        (O_SERVICE_HOURS, _number(50, 5000, 50, "h")),
    ],
    "notifications": [
        (O_NOTIFY, _entities(["notify"])),
    ],
    # Hardware, set once
    "entities": ENTITY_FIELDS,
    "term": [
        (O_TERM_DELTA, _number(0.1, 3, 0.1, "°C")),
        (O_TERM_SETPOINT, _number(7, 25, 1, "°C")),
    ],
    "eeprom": [
        (O_MAX_WRITES, _number(2, 100, 1)),
    ],
}
OPEN_SECTIONS = ("targets", "schedule")


# Setup flow, second screen: what cannot be guessed
START_FIELDS: list[tuple[str, Any]] = [
    field
    for field in SECTIONS["targets"] + SECTIONS["schedule"]
    if field[0] in (O_COMFORT_TARGET, O_ECO_TARGET, O_DAY_TARGET, O_NIGHT_TARGET, O_DAY_START, O_NIGHT_START)
]
INITIAL_PRESETS = [AUTO, ECO, COMFORT, "off"]


def _field(key: str, value: Any) -> vol.Marker:
    """Required field when NovaLink cannot work without it; everything optional is clearable."""
    if key in LIST_OPTIONS or (key in ENTITY_KEYS and key not in REQUIRED_ENTITY_KEYS):
        return vol.Optional(key, description={"suggested_value": value})
    if value is None:
        return vol.Required(key)
    return vol.Required(key, default=value)


def _required_schema(current: dict) -> vol.Schema:
    return vol.Schema({_field(k, current.get(k)): sel for k, sel in ENTITY_FIELDS if k in REQUIRED_ENTITY_KEYS})


def _entity_errors(hass: HomeAssistant, values: dict, entry_id: str | None = None) -> dict[str, str]:
    """Wrong entities; an unavailable entity is accepted (the stove may be unplugged)."""
    errors: dict[str, str] = {}

    def is_float(text: str) -> bool:
        try:
            float(text)
        except ValueError:
            return False
        return True

    for key, check in (
        (CONF_TEMPERATURE, is_float),
        (CONF_SETPOINT, is_float),
        (CONF_STATE, lambda text: is_float(text) or parse_state(text) is not None),
    ):
        state = hass.states.get(values[key])
        if state is None:
            errors[key] = "entity_not_found"
        elif state.state not in ("unavailable", "unknown") and not check(state.state):
            errors[key] = "not_a_stove_state" if key == CONF_STATE else "not_a_number"
    if hass.states.get(values[CONF_SWITCH]) is None:
        errors[CONF_SWITCH] = "entity_not_found"
    used = used_entities(hass, entry_id)
    errors |= {key: "already_used" for key in EXCLUSIVE_ENTITY_KEYS if values.get(key) in used}
    return errors


def _free_name(hass: HomeAssistant) -> str:
    """NovaLink, then NovaLink 2, NovaLink 3…"""
    taken = {entry.title for entry in hass.config_entries.async_entries(DOMAIN)}
    number, name = 1, NAME
    while name in taken:
        number += 1
        name = f"{NAME} {number}"
    return name


class NovaLinkConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._name = NAME
        self._entities: dict[str, str] = {}
        self._detected: dict[str, str] = {}  # entities found on the board, the optional ones kept

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Required stove entities, pre-filled when a NovaLink board is found."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _entity_errors(self.hass, user_input)
            if not errors:
                # The optional entities found on the board (power level) come along, when the stove
                # state chosen is the one of that board
                same_board = self._detected.get(CONF_STATE) == user_input.get(CONF_STATE)
                optional = {k: v for k, v in self._detected.items() if k not in REQUIRED_ENTITY_KEYS}
                self._entities = {**(optional if same_board else {}), **user_input}
                self._name = self._entities.pop(CONF_NAME).strip() or _free_name(self.hass)
                return await self.async_step_start()
        if user_input is None:
            self._detected = detect_entities(self.hass)
        current = user_input or {CONF_NAME: _free_name(self.hass), **self._detected}
        name = vol.Schema({vol.Required(CONF_NAME, default=current[CONF_NAME]): selector.TextSelector()})
        return self.async_show_form(
            step_id="user",
            errors=errors,
            data_schema=name.extend(_required_schema(current).schema),
        )

    async def async_step_start(self, user_input: dict | None = None) -> ConfigFlowResult:
        """First mode, targets and hours. Everything else has a default, in Configure."""
        if user_input is not None:
            initial = user_input.pop(CONF_INITIAL_PRESET)
            return self.async_create_entry(
                title=self._name,
                data={**self._entities, CONF_INITIAL_PRESET: initial},
                options={**DEFAULT_OPTIONS, **user_input},
            )
        presets = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=INITIAL_PRESETS,
                translation_key=CONF_INITIAL_PRESET,
            )
        )
        schema: dict = {vol.Required(CONF_INITIAL_PRESET, default=AUTO): presets}
        schema |= {vol.Required(k, default=DEFAULT_OPTIONS[k]): sel for k, sel in START_FIELDS}
        return self.async_show_form(step_id="start", data_schema=vol.Schema(schema))

    async def async_step_reconfigure(self, user_input: dict | None = None) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _entity_errors(self.hass, user_input, entry.entry_id)
            if not errors:
                # Entities set here win over older values stored in the options
                options = {k: v for k, v in entry.options.items() if k not in user_input}
                return self.async_update_reload_and_abort(entry, data={**entry.data, **user_input}, options=options)
        return self.async_show_form(
            step_id="reconfigure",
            errors=errors,
            data_schema=_required_schema(user_input or {**entry.data, **entry.options}),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return NovaLinkOptionsFlow()


class NovaLinkOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        current = {**self.config_entry.data, **normalize_options(dict(self.config_entry.options))}
        if user_input is not None:
            # Optional fields left empty are cleared
            flat: dict = {key: None for key in ENTITY_KEYS if key not in REQUIRED_ENTITY_KEYS}
            flat.update({key: [] for key in LIST_OPTIONS})
            for values in user_input.values():
                flat.update(values)
            # Field errors cannot be shown inside a section: one message for the form
            bad = _entity_errors(self.hass, flat, self.config_entry.entry_id)
            # An entity lost since it was chosen does not prevent the other settings
            bad = {k: v for k, v in bad.items() if v != "entity_not_found" or flat.get(k) != current.get(k)}
            if bad:
                errors["base"] = next(iter(bad.values()))
                current.update(flat)
            else:
                options = {**self.config_entry.options, **flat}
                for former in (O_HYSTERESIS, O_DELTA_BELOW, O_DELTA_ABOVE):
                    options.pop(former, None)  # replaced by the deltas of each preset
                return self.async_create_entry(data=options)
        schema = {
            vol.Required(name): section(
                vol.Schema({_field(key, current.get(key)): sel for key, sel in fields}),
                {"collapsed": name not in OPEN_SECTIONS},
            )
            for name, fields in SECTIONS.items()
        }
        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema), errors=errors)
