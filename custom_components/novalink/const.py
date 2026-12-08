"""Constants for NovaLink."""

from __future__ import annotations

DOMAIN = "novalink"
NAME = "NovaLink"  # default name of a stove

# Stove entities (entry data, chosen at setup)
CONF_TEMPERATURE = "temperature_sensor"
CONF_STATE = "state_sensor"
CONF_SWITCH = "power_switch"
CONF_SETPOINT = "setpoint"
CONF_POWER = "power_level"
CONF_PRESENCE = "presence"
CONF_INITIAL_PRESET = "initial_preset"  # first start only
CONF_FALLBACK_TEMPERATURE = "fallback_temperature_sensor"  # optional: the probe of the stove
CONF_TERM = "term_switch"  # optional: thermostat demand (TERM contact), on = closed = work
CONF_HEARTBEAT = "heartbeat"  # optional: number of the board, written every minute (RAM)
CONF_OUTDOOR = "outdoor_temperature_sensor"  # optional: learns the heating rate vs outdoor
CONF_SMOKE = "smoke_temperature_sensor"  # optional: a fire weaker than usual is noticed
CONF_PELLET_LEVEL = "pellet_level_sensor"  # optional: distance (m) from the hopper lid to the pellets
CONF_DAY_SCHEDULE = "day_schedule"  # optional: schedule helper or Scheduler switch, on = day (Auto)

# Entities can be changed later in the options (a change reloads the entry)
ENTITY_KEYS = (
    CONF_SWITCH,
    CONF_TEMPERATURE,
    CONF_FALLBACK_TEMPERATURE,
    CONF_STATE,
    CONF_SETPOINT,
    CONF_POWER,
    CONF_PRESENCE,
    CONF_TERM,
    CONF_OUTDOOR,
    CONF_SMOKE,
    CONF_HEARTBEAT,
    CONF_PELLET_LEVEL,
    CONF_DAY_SCHEDULE,
)
REQUIRED_ENTITY_KEYS = (CONF_SWITCH, CONF_TEMPERATURE, CONF_STATE, CONF_SETPOINT)
# Written or tracked for one stove: never shared by two entries
EXCLUSIVE_ENTITY_KEYS = (CONF_SWITCH, CONF_STATE, CONF_SETPOINT, CONF_POWER, CONF_TERM, CONF_HEARTBEAT)
OPTIONAL_ENTITY_KEYS = tuple(k for k in ENTITY_KEYS if k not in REQUIRED_ENTITY_KEYS)

# Presets of the climate entity
COMFORT = "comfort"
ECO = "eco"
AUTO = "auto"
AWAY = "away"
BOOST = "boost"
MANUAL = "manual"
PRESETS = [AUTO, COMFORT, ECO, AWAY, BOOST, MANUAL]
# The stove regulates on its own setpoint
STOVE_REGULATED = {COMFORT, BOOST, MANUAL}
# NovaLink lights below target - hysteresis and stops at target + hysteresis
HYSTERESIS_PRESETS = {ECO, AUTO, AWAY}

# Options (Configure dialog)
O_COMFORT_TARGET = "comfort_target"
O_ECO_TARGET = "eco_target"
O_DAY_TARGET = "day_target"
O_NIGHT_TARGET = "night_target"
O_AWAY_TARGET = "away_target"
O_BOOST_TARGET = "boost_target"
O_HYSTERESIS = "hysteresis"  # 1.0 single value, migrated to the two below
O_DELTA_BELOW = "delta_below"  # up to 2.5, migrated to one per preset
O_DELTA_ABOVE = "delta_above"
# Per preset: ignition at target - below, stop at target + above
DELTAS = {preset: (f"{preset}_delta_below", f"{preset}_delta_above") for preset in (AUTO, ECO, AWAY)}
DELTA_KEYS = tuple(key for pair in DELTAS.values() for key in pair)
O_MIN_BURN = "min_burn_time"  # minutes before a stop on the threshold
O_MAX_TEMPERATURE = "max_temperature"  # safety, every preset
O_PROBE_MARGIN = "probe_margin"  # how much hotter the stove probe gets than the room
O_SILENT = "silent_sensor"  # minutes without any report from the room sensor
O_FROZEN = "frozen_sensor"  # minutes without any change while working
O_MIN_OFF = "min_off_time"
O_MAX_FAILED = "max_failed_ignitions"  # in a row, then no more attempt
O_DAY_START = "day_start"
O_NIGHT_START = "night_start"
O_PREHEAT = "preheat"
O_PREHEAT_MAX = "preheat_max"
O_PREHEAT_STRATEGY = "preheat_strategy"  # power of the pre-heat, hence its duration
O_BOOST_DURATION = "boost_duration"
O_AUTO_AWAY = "auto_away"
O_AUTO_AWAY_DELAY = "auto_away_delay"
O_QUIET_NIGHT = "quiet_night"
O_QUIET_NIGHT_POWER = "quiet_night_power"
O_ADAPTIVE_POWER = "adaptive_power"
O_PREFERRED_POWER = "preferred_power"
O_MAX_POWER = "max_power"
O_POWER_STEP = "power_step"  # minutes between two power changes
O_REACH = "reach_time"  # hours to reach the stop threshold (or the target)
O_MAX_WRITES = "max_eeprom_writes"  # per day
O_TERM_DELTA = "term_delta"  # Comfort / Boost with TERM: back to work at target - this
O_TERM_SETPOINT = "term_setpoint"  # stove setpoint with TERM (its own probe as a backup)
O_WINDOWS = "windows"  # window / door binary sensors (list)
O_WINDOW_DELAY = "window_delay"  # minutes open before the pause
O_NOTIFY = "notify_entities"  # notify entities for the alerts (list)
O_HOPPER_KG = "hopper_capacity"  # kg of pellets in the full hopper
O_PELLET_KWH = "pellet_energy"  # kWh given by a kg of pellets (energy dashboard)
O_LOW_LEVEL = "low_level"  # % of the hopper: alert
O_NIGHT_PELLETS = "night_pellet_alert"  # alert at night start when the pellets will not last
O_CLEANING_HOURS = "cleaning_interval"  # burning hours between two cleanings
O_SERVICE_HOURS = "service_interval"  # burning hours between two services
LIST_OPTIONS = (O_WINDOWS, O_NOTIFY)

SLOW, MEDIUM, FAST = "slow", "medium", "fast"
PREHEAT_STRATEGIES = [SLOW, MEDIUM, FAST]

DEFAULT_OPTIONS: dict = {
    O_COMFORT_TARGET: 21.0,
    O_ECO_TARGET: 19.5,
    O_DAY_TARGET: 20.0,
    O_NIGHT_TARGET: 17.0,
    O_AWAY_TARGET: 14.0,
    O_BOOST_TARGET: 23.0,
    "auto_delta_below": 1.5,
    "auto_delta_above": 1.5,
    "eco_delta_below": 2.0,
    "eco_delta_above": 2.0,
    "away_delta_below": 2.0,
    "away_delta_above": 2.0,
    O_MIN_BURN: 30,
    O_MAX_TEMPERATURE: 28.0,
    O_FROZEN: 240,
    O_SILENT: 240,
    O_PROBE_MARGIN: 5,
    O_MIN_OFF: 30,
    O_MAX_FAILED: 2,
    O_DAY_START: "07:00:00",
    O_NIGHT_START: "22:30:00",
    O_PREHEAT: True,
    O_PREHEAT_MAX: 120,
    O_PREHEAT_STRATEGY: FAST,
    O_BOOST_DURATION: 120,
    O_AUTO_AWAY: True,
    O_AUTO_AWAY_DELAY: 15,
    O_QUIET_NIGHT: True,
    O_QUIET_NIGHT_POWER: 2,
    O_ADAPTIVE_POWER: True,
    O_PREFERRED_POWER: 1,
    O_MAX_POWER: 5,
    O_POWER_STEP: 30,
    O_REACH: 3.0,
    O_MAX_WRITES: 20,
    O_TERM_DELTA: 0.5,
    O_TERM_SETPOINT: 15,
    O_WINDOWS: [],
    O_WINDOW_DELAY: 2,
    O_NOTIFY: [],
    O_HOPPER_KG: 15.0,
    O_PELLET_KWH: 4.8,
    O_LOW_LEVEL: 20.0,
    O_NIGHT_PELLETS: False,
    O_CLEANING_HOURS: 30,
    O_SERVICE_HOURS: 1500,
}

# Micronova state codes (RAM 0x21)
KNOWN_CODES = range(11)  # anything else is a communication glitch
ALARMS = {8, 9, 10}  # 8: general alarm on the X100 EVO ("no pellets" elsewhere), 9: ignition failure
# Cause of the alarm read by the NovaLink board ("Alarm code" sensor, RAM 0x33 on the X100 EVO): 0 out of an
# alarm. Measured: 0x01 smoke probe (2026-11-14), 0x08 failed ignition (2026-11-30), 0x10 no pellets (2026-11-24)
ALARM_CAUSES = {0x01: "smoke_probe", 0x08: "no_ignition", 0x10: "no_pellets"}
# Same causes from the text of the stove display (X100 EVO, French)
ALARM_TEXTS = (("MANQUE GRANULES", "no_pellets"), ("MANQUE ALLUMAGE", "no_ignition"), ("SONDE FUMEE", "smoke_probe"))
BOARD_ALARM_CODE = ("alarm code", "code alarme")
BOARD_DISPLAY_TEXT = ("display text", "texte afficheur")
BOARD_ACKNOWLEDGE = ("acknowledge alarm", "acquitter l'alarme")  # button of the board (guarded: alarm states only)
EVENT_ALERT = "novalink_alert"  # fired with every alert: entry_id, name, type, text, title, message
ACTION_ACKNOWLEDGE = "NOVALINK_ACKNOWLEDGE"  # mobile app notification action, followed by the entry id
BURNING = {3, 4, 5}  # fire present, work, brazier cleaning (maintenance hours)
OFF = 0
IGNITION = {1, 2, 3}  # start, pellet loading, fire present
STABLE = {4, 7}  # work, standby: the only states where NovaLink stops the stove on its own
BRAZIER_CLEANING = 5
FINAL_CLEANING = 6
WORK = 4
STANDBY = 7

MAX_STOVE_SETPOINT = 40
DEFAULT_HEATING_RATE = 2.0  # °C/h until learnt, on the probe of the stove
ROOM_HEATING_RATE = 0.4  # the same, on a room sensor (much slower)
FRESH = 10  # minutes: an older report decides nothing about the power
MIN_MEASURES = 3  # measures before something learnt is used
KEPT_MEASURES = 12  # last measures kept per power level
KEPT_REST = 24  # and at rest
MEASURE_MINUTES = 40  # shortest measure
REST_SETTLE = 60  # minutes after a stop before the room cools down on its own
MIN_REST_GAP = 4.0  # °C over the outdoor temperature: a smaller gap says nothing
DEFAULT_LOSS = 0.03  # °C/h per °C over the outdoor temperature, until learnt
USUAL_GAP = 12.0  # °C: where the rise of whole cycles is assumed to have been learnt
POWER_GAIN = 0.2  # a power level not measured yet: each one adds this part of the power 1
LOSS_RANGE = (0.005, 0.15)
MAX_RATE = 3.0  # °C/h: more is not the stove
WEAK_FIRE = 0.85  # of the usual smoke - room difference: weak fire...
WEAK_FIRE_END = 0.92  # ... until it is back above this
PEAK_SMOKE = 0.94  # the best smoke of the current work, a little above the usual one
FIRE_SETTLE = 30  # minutes of steady work before the smoke means something
SMOKE_AVERAGE = 10  # minutes
WEAK_FIRE_ALERT = 20  # minutes
WEAK_FIRE_MEMORY = 60  # minutes: an alarm this soon after a weak fire is explained by it
PREHEAT_MIN = 0.5  # °C missing before a pre-heat is worth an ignition
PREHEAT_CLIMB = 2  # levels a pre-heat may add to the one of its strategy
MAX_TEMPERATURE_MARGIN = 2.0  # °C under the safety limit: no power increase any more
PREHEAT_KEPT = 6  # pre-heats kept for the correction of the expected rise
PREHEAT_MIN_GAIN = 0.8  # °C: a smaller pre-heat is not measured
PREHEAT_RATIO_MIN, PREHEAT_RATIO_MAX = 0.5, 2.0  # bounds of one measure
PREHEAT_IGNITION = 15  # minutes between the ignition and the first degrees
REPEAT_SETTLE = 120  # s: a sensor may send its former value again just before the new one
PREHEAT_CHAIN = 30  # minutes of final cleaning and margin: a night heating that would stop closer to the
# pre-heat than this + the minimum off time goes straight on into the pre-heat
PREHEAT_BELOW = 0.2  # °C: pre-heat lights just below the target, not at target - delta
JUMP = 2.0  # °C: a sudden change of the room sensor waits to be confirmed...
JUMP_HOLD = 30  # ... for this many minutes
ROOM_HOLD = 10  # minutes a lost room sensor keeps its last value before the stove probe replaces it
COMMAND_COOLDOWN = 180  # s between two on/off commands sent by NovaLink
SHORT_IGNITION = 5  # minutes: an ignition cut sooner, without alarm, was probably stopped by hand
WRITE_COOLDOWN = 60  # s between two writes (EEPROM) of the same stove value
MIN_BURN_MARGIN = 1.0  # °C over the stop threshold: stop even before the minimum burn time
MAX_TEMPERATURE_RELEASE = 1.0  # °C under the safety limit before a new ignition
SERVICE_TIMEOUT = 30  # s for a service call
UNREACHABLE_ALERT = 15  # minutes without the stove state before an alert
TERM_COOLDOWN = 300  # s between two switches of the TERM contact
SETTLE = 30  # s a wanted setpoint or manual power must stay unchanged before it is written

SIGNAL_UPDATE = f"{DOMAIN}_update"

# Stove state as text: ESPHome micronova component, NovaLink lambda firmware, French labels
STATE_CODES: dict[str, int] = {
    "off": 0,
    "start": 1,
    "pellets loading": 2,
    "pellet loading": 2,
    "ignition": 3,
    "working": 4,
    "brazier cleaning": 5,
    "final cleaning": 6,
    "standby": 7,
    "no pellets alarm": 8,
    "alarm": 8,
    "no ignition alarm": 9,
    "ignition failed": 9,
    "undefined alarm": 10,
    "éteint": 0,
    "démarrage": 1,
    "chargement granulés": 2,
    "feu présent": 3,
    "travail": 4,
    "nettoyage brasero": 5,
    "nettoyage final": 6,
    "veille": 7,
    "alarme": 8,
    "échec allumage": 9,
}

# A cycle: from the ignition to the final cleaning
RUNNING = {1, 2, 3, 4, 5, 7}

DEFAULT_POWER_RANGE = (1, 5)  # when the power entity gives no limits
