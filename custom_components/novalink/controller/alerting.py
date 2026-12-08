"""Alerts: when to send them, once until the situation clears."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import Event
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .. import pellets
from ..alerts import action_title, message
from ..const import (
    ACTION_ACKNOWLEDGE,
    ALARMS,
    BOARD_ACKNOWLEDGE,
    BRAZIER_CLEANING,
    CONF_TEMPERATURE,
    DOMAIN,
    EVENT_ALERT,
    HYSTERESIS_PRESETS,
    O_CLEANING_HOURS,
    O_FROZEN,
    O_LOW_LEVEL,
    O_NOTIFY,
    O_SERVICE_HOURS,
    RUNNING,
    UNREACHABLE_ALERT,
    WEAK_FIRE_MEMORY,
    WORK,
)
from .util import fmt


class AlertingMixin:
    """Part of StoveController."""

    def _check_alerts(self, now: datetime, code: int | None, temperature: float | None) -> None:
        o = self.options
        # Nothing to regulate on while the stove burns
        if temperature is None and code in RUNNING and self.enabled:
            self._no_temperature_since = self._no_temperature_since or now
            minutes = int((now - self._no_temperature_since).total_seconds() / 60)
            if minutes >= UNREACHABLE_ALERT:
                self._alert("no_temperature", minutes=minutes)
        else:
            self._no_temperature_since = None
            if temperature is not None:
                self._clear("no_temperature")
        # Regulating on the stove probe instead of the room sensor
        if (
            self.on_room_sensor
            and temperature is not None
            and self.temperature_source() != self.entity(CONF_TEMPERATURE)
        ):
            self._silent_since = self._silent_since or now
            if now - self._silent_since >= timedelta(minutes=UNREACHABLE_ALERT):
                self._alert("silent_sensor")
        else:
            self._silent_since = None
            self._clear("silent_sensor")
        # A probe that never moves while the stove heats the room at work
        if code not in (WORK, BRAZIER_CLEANING) or self.preset not in HYSTERESIS_PRESETS:
            self._steady = None
            self._clear("frozen_sensor")
        elif temperature is not None:
            if self._steady is None or self._steady[0] != temperature:
                self._steady = (temperature, now)
                self._clear("frozen_sensor")
            hours = (now - self._steady[1]).total_seconds() / 3600
            if o[O_FROZEN] and hours * 60 >= o[O_FROZEN]:
                self._alert("frozen_sensor", hours=fmt(round(hours, 1)), temperature=fmt(temperature))
        # Stove unreachable, or in a state NovaLink does not know (only while it is on)
        if code is None:
            self._unreachable_since = self._unreachable_since or now
            minutes = int((now - self._unreachable_since).total_seconds() / 60)
            if self.enabled and minutes >= UNREACHABLE_ALERT:
                if (text := self.state_text()) is None:
                    self._alert("unreachable", minutes=minutes)
                else:
                    self._alert("unknown_state", state=text)
            return
        self._unreachable_since = None
        self._clear("unknown_state")
        if self._clear("unreachable"):
            self._alert("reachable")
            self._clear("reachable")
        if code in ALARMS:
            cause, display = self.alarm_cause()
            if cause is not None:
                self._alarm_cause = cause  # kept for the acknowledgement: the code may come late or be cleared
                if cause == "no_pellets":
                    self._no_pellets_after_all()
            weak = self._weak_seen
            ack = ("acknowledge",) if self.board_entity(BOARD_ACKNOWLEDGE, "button") else ()
            if (
                cause in (None, "no_pellets")
                and weak is not None
                and now - weak[1] <= timedelta(minutes=WEAK_FIRE_MEMORY)
            ):
                since = dt_util.as_local(weak[0]).strftime("%H:%M")
                self._alert("alarm", text="alarm_weak_fire", actions=ack, code=code, since=since)
            elif cause is not None:
                self._alert("alarm", text=f"alarm_{cause}", actions=ack, code=code, display=display or "")
            elif display:
                self._alert("alarm", text="alarm_display", actions=ack, code=code, display=display)
            else:
                self._alert("alarm", actions=ack, code=code)
        else:
            self._clear("alarm")
        level = self.hopper_level()
        if level is not None:
            if level <= o[O_LOW_LEVEL]:
                self._alert("low_level", percent=f"{level:.0f}", kg=f"{self.stock_kg():.1f}")
            elif level > o[O_LOW_LEVEL] + pellets.LOW_LEVEL_CLEAR:
                self._clear("low_level")
        for key, hours, interval in (
            ("cleaning_due", self.state["hours_cleaning"], o[O_CLEANING_HOURS]),
            ("service_due", self.state["hours_service"], o[O_SERVICE_HOURS]),
        ):
            if hours >= interval:
                self._alert(key, hours=int(hours))
            else:
                self._clear(key)

    def _alert(self, key: str, *, text: str | None = None, actions: tuple[str, ...] = (), **values: Any) -> None:
        """Sends an alert once; `_clear` re-arms it. `text`: another message for this alert.
        `actions`: buttons of the notification, on the phones of the mobile app (see `_on_action`)."""
        if self.state["alerts"].get(key):
            return
        self.state["alerts"] = {**self.state["alerts"], key: True}
        self._save()
        title, body = message(self.hass.config.language, text or key, **values)
        if len(self.hass.config_entries.async_entries(DOMAIN)) > 1:
            title = f"{title} ({self.name})"  # which stove
        self._log(f"Alert: {title} – {body}")
        # For automations: every alert, whatever the notify entities
        self.hass.bus.async_fire(
            EVENT_ALERT,
            {
                "entry_id": self.entry.entry_id,
                "name": self.name,
                "type": key,
                "text": text or key,
                "title": title,
                "message": body,
            },
        )
        buttons = [
            {
                "action": f"{ACTION_ACKNOWLEDGE}_{self.entry.entry_id}",
                "title": action_title(self.hass.config.language, a),
            }
            for a in actions
        ]
        for entity_id in self.options[O_NOTIFY] or ():
            service = self._mobile_app_service(entity_id) if buttons else None
            if service is not None:
                data = {"title": title, "message": body, "data": {"actions": buttons}}
                self.hass.async_create_task(self._call("notify", service, data))
            else:
                self.hass.async_create_task(
                    self._call("notify", "send_message", {"entity_id": entity_id, "title": title, "message": body})
                )

    def _mobile_app_service(self, entity_id: str) -> str | None:
        """Notify service of the mobile app behind a notify entity: the one that takes buttons."""
        entry = er.async_get(self.hass).async_get(entity_id)
        if entry is None or entry.platform != "mobile_app" or entry.device_id is None:
            return None
        device = dr.async_get(self.hass).async_get(entry.device_id)
        if device is None:
            return None
        service = f"mobile_app_{slugify(device.name_by_user or device.name or '')}"
        return service if self.hass.services.has_service("notify", service) else None

    async def _on_action(self, event: Event) -> None:
        """A button of a notification was pressed on a phone."""
        if event.data.get("action") != f"{ACTION_ACKNOWLEDGE}_{self.entry.entry_id}":
            return
        button = self.board_entity(BOARD_ACKNOWLEDGE, "button")
        if self.stove_code() not in ALARMS or button is None:
            self._log("Acknowledge from the notification: no alarm any more, nothing done")
            return
        if await self._call("button", "press", {"entity_id": button}):
            self._log("Alarm acknowledged from the notification")

    def _clear(self, key: str) -> bool:
        if not self.state["alerts"].get(key):
            return False
        self.state["alerts"] = {k: v for k, v in self.state["alerts"].items() if k != key}
        self._save()
        return True
