"""Controller of one stove: reads it, applies the decisions of logic.py, persists its state.

The work is split by concern into mixins (readings, heating, cycles, presets, alerting, hopper,
actuators); this class holds the state and the life cycle, and runs one evaluation at a time.
"""

from __future__ import annotations

import asyncio
import logging
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .. import pellets
from ..const import (
    AUTO,
    BURNING,
    CONF_FALLBACK_TEMPERATURE,
    CONF_HEARTBEAT,
    CONF_INITIAL_PRESET,
    CONF_PELLET_LEVEL,
    CONF_SETPOINT,
    CONF_SMOKE,
    CONF_STATE,
    CONF_SWITCH,
    CONF_TEMPERATURE,
    CONF_TERM,
    DEFAULT_HEATING_RATE,
    DOMAIN,
    ECO,
    ENTITY_KEYS,
    IGNITION,
    O_PREHEAT_STRATEGY,
    O_PROBE_MARGIN,
    O_WINDOWS,
    PRESETS,
    ROOM_HEATING_RATE,
    SIGNAL_UPDATE,
    STANDBY,
)
from ..logic import (
    Decision,
    Inputs,
    decide,
    normalize_options,
)
from .actuators import ActuatorsMixin
from .alerting import AlertingMixin
from .cycles import CyclesMixin
from .heating import HeatingMixin
from .hopper import HopperMixin
from .presets import PresetsMixin
from .readings import ReadingsMixin
from .state import DATETIMES, INITIAL_STATE
from .util import float_state, fmt

_LOGGER = logging.getLogger(__package__)


class StoveController(
    ReadingsMixin, HeatingMixin, AlertingMixin, HopperMixin, ActuatorsMixin, CyclesMixin, PresetsMixin
):
    """One driven stove."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.state: dict[str, Any] = deepcopy(INITIAL_STATE)
        self.decision = Decision()
        self.rise: float | None = None
        self._lock = asyncio.Lock()
        self._unsubs: list = []
        self._known_code: int | None = None
        self._alarm_since: datetime | None = None  # the stove went into an alarm (unknown after a restart)
        self._alarm_cause: str | None = None  # its cause, read while it lasts
        self._failure_unexplained = False  # an ignition failure counted before the cause of its alarm was known
        self._day_seen: datetime | None = None  # last evaluation in the day, in Auto (whole nights)
        self._seen_power: int | None = None  # power level and stove setpoint last read, to see a change
        self._seen_setpoint: float | None = None  # made on the stove panel
        self._last_command: datetime | None = None
        self._last_service: str | None = None
        self._cut = False  # the thermostat was turned off during the ignition
        self._stop_cycle = False  # the user ends this heating, the preset stays
        self._stop_asked = False  # the switch of the stove was turned off during the ignition
        self._last_regulation: datetime | None = None
        self._last_writes: dict[str, tuple[datetime, float, int]] = {}  # when, value, attempts
        self._empty_since: datetime | None = None
        self._started_at = dt_util.utcnow()
        self._rate_mark: datetime | None = None  # start of the current per-power measure
        self._rest_mark: datetime | None = None  # start of the current measure at rest
        self._repeat_since: datetime | None = None  # the sensor reports its former value again
        self._fire: dict | None = None  # smoke averaged since the power is steady
        self.weak_fire = False
        self._weak_since: datetime | None = None
        self._weak_seen: tuple[datetime, datetime] | None = None  # last weak fire: since, until
        self.needed: float | None = None  # rise needed to reach the goal in time
        self._hopper_seen: datetime | None = None  # when the pellet level was last read
        self._hopper_segment: dict | None = None  # steady burn being measured: power, readings
        self._pending: dict[str, tuple[float, datetime]] = {}
        self._settle_unsub = None
        self._running = False  # between the start of Home Assistant and the unload
        self._no_temperature_since: datetime | None = None
        self._silent_since: datetime | None = None
        self._accepted: tuple[float, datetime] | None = None  # room sensor: last trusted value
        self._jump: tuple[float, datetime] | None = None  # a sudden value, not trusted yet
        self._last_room: tuple[float, datetime] | None = None  # room sensor: last value used
        self._steady: tuple[float, datetime] | None = None  # room temperature and since when
        self._budget_warned = False
        self._last_accum: datetime | None = None
        self._unreachable_since: datetime | None = None
        self._window_since: datetime | None = None
        self.name = entry.title
        self.entities = self.entity_config()

    # ---- accessors -------------------------------------------------------------------------
    @property
    def options(self) -> dict:
        return normalize_options(dict(self.entry.options))

    def entity_config(self) -> dict[str, Any]:
        """Stove entities: options (editable) first, then the setup data."""
        merged = {**self.entry.data, **self.entry.options}
        config: dict[str, Any] = {key: merged.get(key) or None for key in ENTITY_KEYS}
        config[O_WINDOWS] = tuple(sorted(merged.get(O_WINDOWS) or ()))
        return config

    def entity(self, key: str) -> str | None:
        return self.entities.get(key)

    @property
    def enabled(self) -> bool:
        return bool(self.state["enabled"])

    @property
    def preset(self) -> str:
        return self.state["preset"] if self.state["preset"] in PRESETS else ECO

    # ---- lifecycle -------------------------------------------------------------------------
    async def async_load(self) -> None:
        if (stored := await self._store.async_load()) is not None:
            for key, stored_value in stored.items():
                value = dt_util.parse_datetime(stored_value) if key in DATETIMES and stored_value else stored_value
                if key in self.state:
                    self.state[key] = value
        # Pellet measures kept before the outlier check (2.16.0)
        self.state["hopper_drops"] = {k: pellets.cleaned(v) for k, v in self.state["hopper_drops"].items()}
        if self.state["rate_sensor"] != self.entity(CONF_TEMPERATURE):
            # No measure across two sensors
            self.state["reports"] = []
            # Another room sensor: same house, same stove, what is known stays and is refined.
            # From or to the probe of the stove (much faster than a room): learn again.
            former = self.state["rate_sensor"]
            probe = self.entity(CONF_FALLBACK_TEMPERATURE)
            same_room = self.on_room_sensor and former is not None and former != probe
            if not same_room and (former is not None or self.on_room_sensor):
                self.state["rate_history"] = []
                self.state["level_measures"] = {}
                self.state["rest_measures"] = []
                self.state["heating_rate"] = ROOM_HEATING_RATE if self.on_room_sensor else DEFAULT_HEATING_RATE
            self.state["rate_sensor"] = self.entity(CONF_TEMPERATURE)
        if stored is None:
            # First start: the mode chosen in the setup flow
            initial = self.entry.data.get(CONF_INITIAL_PRESET, ECO)
            self.state["enabled"] = initial != "off"
            if initial in PRESETS:
                self.state["preset"] = initial
        self._new_day_reset()

    async def async_start(self) -> None:
        if (code := self.stove_code()) is not None:
            self._resume(code)

        tracked = sorted(
            {
                e
                for k, e in self.entities.items()
                if e and k not in (O_WINDOWS, CONF_HEARTBEAT, CONF_SMOKE, CONF_PELLET_LEVEL)
            }
            | set(self.entities[O_WINDOWS])
        )
        self._unsubs += [
            async_track_state_change_event(self.hass, tracked, self._on_state_change),
            async_track_time_interval(self.hass, self._on_tick, timedelta(minutes=1)),
            async_track_time_change(self.hass, self._on_midnight, hour=0, minute=0, second=0),
        ]
        self._unsubs.append(self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._on_service))
        self._unsubs.append(self.hass.bus.async_listen("mobile_app_notification_action", self._on_action))
        self._unsubs.append(async_at_started(self.hass, self._on_started))

    async def async_stop(self) -> None:
        self._running = False
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._settle_unsub is not None:
            self._settle_unsub()
            self._settle_unsub = None
        await self._store.async_save(self._serialize())

    async def async_forget(self) -> None:
        """The entry is removed: so is what it remembered."""
        await self._store.async_remove()

    def _serialize(self) -> dict:
        return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in self.state.items()}

    def _save(self) -> None:
        self._store.async_delay_save(self._serialize, 5)

    # ---- events ----------------------------------------------------------------------------
    async def _on_started(self, _hass: HomeAssistant) -> None:
        self._running = True
        await self.async_evaluate()

    async def _on_tick(self, _now: datetime) -> None:
        await self.async_evaluate()
        await self._beat()

    async def _beat(self) -> None:
        """Tells the board that NovaLink is regulating, with the temperature it uses. Without it
        (Home Assistant, the network or every sensor lost) the board protects the stove itself."""
        temperature = self.temperature()
        if temperature is None:
            temperature = float_state(self.hass, self.entity(CONF_FALLBACK_TEMPERATURE))
        entity_id = self.entity(CONF_HEARTBEAT)
        if not self._running or temperature is None or not entity_id:
            return
        state = self.hass.states.get(entity_id)
        if state is None or state.state == "unavailable":
            return
        low, high = self._limits(CONF_HEARTBEAT, temperature, temperature)
        await self._call(
            entity_id.split(".")[0],
            "set_value",
            {
                "entity_id": entity_id,
                "value": round(min(max(temperature, low), high), 1),
            },
        )

    @callback
    def _on_service(self, event: Event) -> None:
        """The stove is turned off with its switch during the ignition: not a failed ignition."""
        switch = self.entity(CONF_SWITCH)
        if not switch or event.data.get("domain") != switch.split(".")[0]:
            return
        if event.data.get("service") not in ("turn_off", "toggle"):
            return
        targets = (event.data.get("service_data") or {}).get("entity_id") or []
        targets = [targets] if isinstance(targets, str) else targets
        if switch in targets and self.stove_code() in IGNITION:
            self._stop_asked = True

    @callback
    def _on_midnight(self, _now: datetime) -> None:
        self._new_day_reset()
        self._publish()

    @callback
    def _on_state_change(self, event: Event) -> None:
        if event.data["entity_id"] == self.entity(CONF_STATE):
            self._track_stove_state()
        self.hass.async_create_task(self.async_evaluate())

    def _new_day_reset(self) -> None:
        today = dt_util.now().date().isoformat()
        if self.state["day"] != today:
            self.state["day"] = today
            self.state["ignitions_today"] = 0
            self.state["eeprom_today"] = 0
            self.state["pellets_today"] = 0.0
            self._budget_warned = False
            self._clear("eeprom_budget")
            self._save()

    # ---- decision loop ---------------------------------------------------------------------
    async def async_evaluate(self) -> None:
        async with self._lock:
            if not self._running:
                return  # Home Assistant is starting, or the entry is being unloaded
            now = dt_util.now()
            self._handle_boost(now)
            self._handle_presence(now)
            code = self.stove_code()
            temperature, source = self.temperature(), self.temperature_source()
            self._watch_fire(now, code, temperature)
            self._sample(now, code, temperature)
            self._accumulate(now, code)
            self._watch_hopper(now, code)
            self._track_night(now)
            self._check_alerts(now, code, temperature)
            self._handle_override(code)
            self._adopt_panel_changes()
            plan = self.preheat_plan()
            inputs = Inputs(
                now=now,
                enabled=self.enabled,
                preset=self.preset,
                options=self.options,
                temperature=temperature,
                state=code,
                stove_setpoint=float_state(self.hass, self.entity(CONF_SETPOINT)),
                last_off=self.state["last_off"],
                heating_rate=self.heating_rate(),
                preheat_rate=plan[2],
                preheat_extra=plan[3],
                cooling=self.cooling(temperature),
                preheat_until=self.state["preheat_until"] if self.preset == AUTO else None,
                term=self.entity(CONF_TERM) is not None,
                regulating=self.regulating(),
                manual_target=self.state["manual_target"],
                target_override=(self.state["override"] or {}).get("target"),
                window_open=self.window_open(now),
                false_start=self.state["lit_on_probe"] and source == self.entity(CONF_TEMPERATURE),
                stop_cycle=self._stop_cycle,
                cut_ignition=self._cut and code in IGNITION,
                ignition_blocked=self.ignition_blocked,
                probe_margin=self.options[O_PROBE_MARGIN] if self.on_room_sensor else 0,
                hottest=self.hottest(),
                burning_since=self.state["burning_since"],
                planning=self.planning(now),
            )
            d = decide(inputs)
            override = self.state["override"]
            if override and self.preset == AUTO and (d.period == "night") != override["night"]:
                # Auto goes from day to night or back: same as a preset change
                self._end_override("day / night change")
                d = decide(replace(inputs, target_override=None))
            if self.preset == AUTO and self.state["preheat_until"] != d.preheat_until:
                if d.preheat_until is not None and temperature is not None:
                    if self.state["preheat_run"] is None and d.target > temperature:
                        burning = code in BURNING or code == STANDBY
                        self.state["preheat_run"] = {
                            "start": now.isoformat() if burning else None,  # else: at the ignition
                            "from": temperature,
                            "target": d.target,
                            "base": plan[2] / self.preheat_factor(),
                            "ignition": 0.0 if burning else plan[3],
                            "power": plan[0],
                        }
                    power = "" if plan[0] is None else f" at power {plan[0]}"
                    self._log(
                        f"Pre-heat ({self.options[O_PREHEAT_STRATEGY]}): {d.target - temperature:.1f} °C missing, "
                        f"{plan[2]:.2f} °C/h expected{power}, to be ready at {d.preheat_until:%H:%M}"
                    )
                self.state["preheat_until"] = d.preheat_until
                self._save()
            self.decision = d
            self._track_preheat(now, d, temperature, code)
            if d.status == "too_hot":
                self._alert("too_hot", temperature=fmt(inputs.hottest))
            else:
                self._clear("too_hot")

            self._track_goal(now, code, d)
            await self._handle_setpoint(d, now)
            if not (d.action == "off" and code in IGNITION):
                self._pending.pop(CONF_SWITCH, None)
            if d.action is not None:
                await self._command(d, inputs, now)
            await self._handle_regulation(d, now, code)
            await self._handle_power(d, now, temperature)
        self._publish()

    def _log(self, message: str) -> None:
        """Logbook, attached to the thermostat (shown on the device page)."""
        _LOGGER.info("%s: %s", self.name, message)
        if not self.hass.services.has_service("logbook", "log"):
            return
        data = {"name": self.name, "message": message, "domain": DOMAIN}
        entity_id = er.async_get(self.hass).async_get_entity_id("climate", DOMAIN, f"{self.entry.entry_id}_thermostat")
        if entity_id is not None:
            data["entity_id"] = entity_id
        self.hass.async_create_task(self.hass.services.async_call("logbook", "log", data))

    @callback
    def _publish(self) -> None:
        async_dispatcher_send(self.hass, f"{SIGNAL_UPDATE}_{self.entry.entry_id}")
