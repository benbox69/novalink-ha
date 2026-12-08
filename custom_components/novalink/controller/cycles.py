"""Heating cycles: ignitions, failed ignitions, stops by hand."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.util import dt as dt_util

from ..const import (
    ALARMS,
    BRAZIER_CLEANING,
    FINAL_CLEANING,
    IGNITION,
    O_MAX_FAILED,
    OFF,
    RUNNING,
    SHORT_IGNITION,
    WORK,
)


class CyclesMixin:
    """Part of StoveController."""

    def _resume(self, code: int) -> None:
        """First state known after a start: what happened meanwhile was not seen."""
        self._known_code = code
        if code not in (WORK, BRAZIER_CLEANING):
            self.state["working_since"] = None
        elif self.state["working_since"] is None:
            self.state["working_since"] = dt_util.now()
        if code not in RUNNING:
            self.state["burning_since"] = None
        elif self.state["burning_since"] is None:
            self.state["burning_since"] = dt_util.now()
        if code == OFF:
            self.state["lit_on_probe"] = False
        if code in (OFF, FINAL_CLEANING) and self.state["cycle"]:
            # The cycle ended unseen: nothing to learn, but the igniter rests from now
            self.state["cycle"] = None
            self.state["last_off"] = dt_util.now()
        self._save()

    def _track_stove_state(self) -> None:
        """Counts ignitions, dates stops and work periods, learns the heating rate."""
        code = self.stove_code()
        if code is None:  # unavailable: keep the last known state
            return
        if self._known_code is None:
            self._resume(code)
            return
        previous, self._known_code = self._known_code, code
        if previous == code:
            return
        now = dt_util.now()
        if code in (OFF, FINAL_CLEANING) or code in ALARMS:
            self._stop_cycle = False
        if previous == OFF and code in IGNITION:
            self._stop_asked = self._cut = self._stop_cycle = False
            self._new_day_reset()
            self.state["ignitions_today"] += 1
            self.state["ignitions_total"] += 1
            self.state["cycle"] = {
                "start": now.isoformat(),
                "temperature": self.temperature(),
                "preset": self.preset,
                "worked": False,
                "source": self.temperature_source(),
            }
        elif code in (FINAL_CLEANING, OFF) and previous not in (FINAL_CLEANING, OFF):
            if previous in IGNITION and (self.state["cycle"] or {}).get("worked") is False:
                if self._stopped_by_hand(now):
                    self._log("Ignition stopped by hand")
                else:
                    self._ignition_failed()
            self._learn(now)
        elif code in ALARMS and previous not in ALARMS:
            self._alarm_since = now
            # Often 8 then 9, also in the middle of the work: an ignition failed only if it was
            # igniting, and a heating cut short says nothing about the room
            cause = self._alarm_cause = self.alarm_cause()[0]
            if previous in IGNITION and (self.state["cycle"] or {}).get("worked") is False:
                if cause == "no_pellets":
                    # Nothing in the brazier: not a failure of the igniter, never a reason to stop trying
                    self._log("Ignition stopped by the stove: no pellets")
                else:
                    # The alarm alert says it with its cause: one notification, not two
                    self._ignition_failed(notify=cause is None)
                    # Counted without a cause yet: taken back if the cause read later is "no pellets"
                    self._failure_unexplained = cause is None
            self.state["cycle"] = None
        if code == WORK:
            self._stop_asked = False
            self._allow_ignition()
            if self.state["cycle"]:
                self.state["cycle"]["worked"] = True
        if code == WORK and self.state["working_since"] is None:
            self.state["working_since"] = now
        elif code not in (WORK, BRAZIER_CLEANING):
            self.state["working_since"] = None
            self._rate_mark = None
        if code not in RUNNING:
            self.state["burning_since"] = None
        elif self.state["burning_since"] is None:
            self.state["burning_since"] = now
        if code == OFF:
            # Out of an alarm (acknowledged, then often a final cleaning): the stove has been stopped
            # since the alarm began, the minimum off time counts from then (November 30: alarm at 00:30,
            # acknowledged at 07:53, it waited until 08:23 for nothing)
            if self._alarm_since is not None:
                self._log("Alarm acknowledged")
            self.state["last_off"] = self._alarm_since or now
            # The cause seen during the alarm: some boards clear their alarm code with the acknowledgement
            if self._alarm_since is not None and (self._alarm_cause or self.alarm_cause()[0]) == "no_pellets":
                if previous == FINAL_CLEANING:
                    # Out of pellets, then a final cleaning: lit again right after it (December 3: lit at
                    # once after 9 -> 0 it failed twice in 30 s, after 8 -> 6 -> 0 it worked)
                    self.state["last_off"] = None
                else:
                    # Acknowledged without a cleaning: the whole minimum off time, from now
                    self.state["last_off"] = now
            self._alarm_since = self._alarm_cause = None
            self._failure_unexplained = False
            self.state["lit_on_probe"] = False
        elif code not in ALARMS and code != FINAL_CLEANING:
            self._alarm_since = self._alarm_cause = None
        self._save()

    def _stopped_by_hand(self, now: datetime) -> bool:
        """Stopped from Home Assistant, or, once in a row, so early that it was the panel or the
        remote of the stove. Beyond that, pellets may be piling up."""
        if self._stop_asked:
            return True
        start = dt_util.parse_datetime(self.state["cycle"]["start"])
        if now - start < timedelta(minutes=SHORT_IGNITION) and not self.state["short_stops"]:
            self.state["short_stops"] = 1
            return True
        return False

    def _no_pellets_after_all(self) -> None:
        """The cause came after the alarm (the alarm code a moment after the state): an ignition that
        stopped for lack of pellets is not a failure."""
        if not self._failure_unexplained:
            return
        self._failure_unexplained = False
        self.state["failed_ignitions"] = max(self.state["failed_ignitions"] - 1, 0)
        self._clear("ignition_failed")
        if not self.ignition_blocked:
            self._clear("ignition_blocked")
        self._save()
        self._log("Ignition stopped by the stove: no pellets (not counted as a failure)")

    def _ignition_failed(self, notify: bool = True) -> None:
        self.state["failed_ignitions"] += 1
        if notify:
            self._alert("ignition_failed")
        if self.ignition_blocked:
            self._alert("ignition_blocked", count=self.state["failed_ignitions"])

    @property
    def ignition_blocked(self) -> bool:
        """Too many failed ignitions in a row: pellets would pile up in the brazier."""
        return self.state["failed_ignitions"] >= self.options[O_MAX_FAILED]

    def _allow_ignition(self) -> None:
        """The stove worked again, or the user asked for it."""
        self.state["failed_ignitions"] = self.state["short_stops"] = 0
        self._clear("ignition_failed")
        self._clear("ignition_blocked")
