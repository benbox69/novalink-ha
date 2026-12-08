"""What the stove entities and sensors say: temperatures, state, power, windows, presence."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.const import STATE_HOME, STATE_ON
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from ..const import (
    ALARM_CAUSES,
    ALARM_TEXTS,
    BOARD_ALARM_CODE,
    BOARD_DISPLAY_TEXT,
    CONF_DAY_SCHEDULE,
    CONF_FALLBACK_TEMPERATURE,
    CONF_OUTDOOR,
    CONF_POWER,
    CONF_PRESENCE,
    CONF_STATE,
    CONF_TEMPERATURE,
    CONF_TERM,
    DEFAULT_POWER_RANGE,
    JUMP,
    JUMP_HOLD,
    MAX_TEMPERATURE_MARGIN,
    O_MAX_TEMPERATURE,
    O_SILENT,
    O_WINDOW_DELAY,
    O_WINDOWS,
    ROOM_HOLD,
)
from ..logic import (
    Planning,
    entity_planning,
    fixed_planning,
    parse_state,
)
from .util import float_state


class ReadingsMixin:
    """Part of StoveController."""

    @property
    def on_room_sensor(self) -> bool:
        """The room sensor is not the probe of the stove."""
        probe = self.entity(CONF_FALLBACK_TEMPERATURE)
        return probe is not None and probe != self.entity(CONF_TEMPERATURE)

    def _room(self) -> float | None:
        """Room sensor; with a probe to fall back on, only as long as it can be trusted."""
        entity_id = self.entity(CONF_TEMPERATURE)
        value = float_state(self.hass, entity_id)
        if not self.on_room_sensor:
            return value
        now = dt_util.utcnow()
        if value is None:
            # A wireless sensor goes away for a few seconds: its last value still holds
            return self._last_room[0] if self._last_room is not None and self._room_expected(now) else None
        room = self._trusted(entity_id, value, now)
        if room is not None:
            self._last_room = (room, now)
        return room

    def _room_expected(self, now: datetime) -> bool:
        """The room sensor has only just been lost (or Home Assistant has only just started)."""
        since = self._started_at if self._last_room is None else self._last_room[1]
        return now - since < timedelta(minutes=ROOM_HOLD)

    def _probe_replaces(self) -> bool:
        """The stove probe stands in for the room sensor, lost for a while or silent."""
        entity_id = self.entity(CONF_TEMPERATURE)
        lost = float_state(self.hass, entity_id) is None
        return not (self.on_room_sensor and lost and self._room_expected(dt_util.utcnow()))

    def _trusted(self, entity_id: str, value: float, now: datetime) -> float | None:
        silent = self.options[O_SILENT]
        if silent and now - self.hass.states.get(entity_id).last_reported > timedelta(minutes=silent):
            return None
        if self._accepted is None or abs(value - self._accepted[0]) <= JUMP:
            self._accepted, self._jump = (value, now), None
            return value
        # Sudden change: the former value holds until it lasts
        if self._jump is None or abs(value - self._jump[0]) > JUMP:
            self._jump = (value, now)
        if now - self._jump[1] >= timedelta(minutes=JUMP_HOLD):
            self._accepted, self._jump = (value, now), None
            return value
        return self._accepted[0]

    def temperature_source(self) -> str | None:
        """Room sensor, or the stove probe when the room sensor is unavailable or silent."""
        if self._room() is not None:
            return self.entity(CONF_TEMPERATURE)
        probe = self.entity(CONF_FALLBACK_TEMPERATURE)
        return probe if self._probe_replaces() and float_state(self.hass, probe) is not None else None

    def temperature(self) -> float | None:
        room = self._room()
        if room is not None:
            return room
        return float_state(self.hass, self.entity(CONF_FALLBACK_TEMPERATURE)) if self._probe_replaces() else None

    def hottest(self) -> float | None:
        """Highest of the room and fallback probes: one of them may be stuck."""
        values = [
            v
            for key in (CONF_TEMPERATURE, CONF_FALLBACK_TEMPERATURE)
            if (v := float_state(self.hass, self.entity(key))) is not None
        ]
        return max(values, default=None)

    def near_limit(self) -> bool:
        """Close to the safety limit: more power would end in a stop."""
        hottest = self.hottest()
        return hottest is not None and hottest >= self.options[O_MAX_TEMPERATURE] - MAX_TEMPERATURE_MARGIN

    def stove_code(self) -> int | None:
        entity_id = self.entity(CONF_STATE)
        state = self.hass.states.get(entity_id) if entity_id else None
        return None if state is None else parse_state(state.state)

    def state_text(self) -> str | None:
        """Raw stove state, None when the stove is unreachable."""
        entity_id = self.entity(CONF_STATE)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in ("unavailable", "unknown"):
            return None
        return state.state

    def board_entity(self, names: tuple[str, ...], domain: str | None = None) -> str | None:
        """Another entity of the board that publishes the stove state, found by its name."""
        entity_id = self.entity(CONF_STATE)
        registry = er.async_get(self.hass)
        state_entry = registry.async_get(entity_id) if entity_id else None
        if state_entry is None or state_entry.device_id is None:
            return None
        for entry in er.async_entries_for_device(registry, state_entry.device_id):
            if (entry.original_name or "").strip().lower() in names and domain in (None, entry.domain):
                return entry.entity_id
        return None

    def board_value(self, names: tuple[str, ...]) -> str | None:
        """State of another entity of the board, found by its name; None when it has none."""
        entity_id = self.board_entity(names)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in ("unavailable", "unknown", ""):
            return None
        return state.state

    def planning(self, now: datetime) -> Planning:
        """Day and night in Auto: from the day schedule entity when it can say, else the fixed times."""
        entity_id = self.entity(CONF_DAY_SCHEDULE)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is not None:
            p = entity_planning(now, self.options, state.domain, state.state, dict(state.attributes))
            if p is not None:
                return p
        return fixed_planning(now, self.options)

    def alarm_cause(self) -> tuple[str | None, str | None]:
        """(cause key, text of the stove display) of an alarm, when the board publishes them.

        The display first: it changes with every alarm, while the alarm code of the X100 EVO stays as
        it was after an acknowledgement (December 3: still 16 once acknowledged), so a new alarm could
        be read with the cause of the former one. The code when the display says nothing known."""
        display = self.board_value(BOARD_DISPLAY_TEXT)
        text = (display or "").upper()
        for words, cause in ALARM_TEXTS:
            if words in text:
                return cause, display
        raw = self.board_value(BOARD_ALARM_CODE)
        try:
            code = int(float(raw)) if raw is not None else 0
        except ValueError:
            code = 0
        return ALARM_CAUSES.get(code), display

    def power_level(self) -> int | None:
        value = float_state(self.hass, self.entity(CONF_POWER))
        return None if value is None else int(value)

    def power_range(self) -> tuple[int, int]:
        """Power levels of this stove, from the limits of its power entity."""
        low, high = self._limits(CONF_POWER, *DEFAULT_POWER_RANGE)
        return int(low), int(high)

    def _limits(self, key: str, low: float, high: float) -> tuple[float, float]:
        entity_id = self.entity(key)
        state = self.hass.states.get(entity_id) if entity_id else None
        attributes = state.attributes if state is not None else {}
        return attributes.get("min", low), attributes.get("max", high)

    def outdoor(self) -> float | None:
        return float_state(self.hass, self.entity(CONF_OUTDOOR))

    def window_open(self, now: datetime) -> bool:
        """A window has been open for the delay (option)."""
        windows = self.entities[O_WINDOWS]
        if not any((st := self.hass.states.get(w)) is not None and st.state == STATE_ON for w in windows):
            self._window_since = None
            return False
        if self._window_since is None:
            self._window_since = now
        return now - self._window_since >= timedelta(minutes=self.options[O_WINDOW_DELAY])

    def regulating(self) -> bool | None:
        """TERM contact: True = open (modulation), None = not configured or unavailable."""
        entity_id = self.entity(CONF_TERM)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state not in ("on", "off"):
            return None
        return state.state == "off"

    def people_home(self) -> int | None:
        entity_id = self.entity(CONF_PRESENCE)
        if not entity_id or (state := self.hass.states.get(entity_id)) is None:
            return None
        if state.state in ("unavailable", "unknown"):
            return None
        try:
            return int(float(state.state))
        except ValueError:
            return 1 if state.state in (STATE_HOME, STATE_ON) else 0
