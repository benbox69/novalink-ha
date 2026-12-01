# Entities and attributes

## Entities created by NovaLink

| Group | Entity | Role |
|---|---|---|
| Controls | Thermostat | Off / Heat, presets, target; power in Manual |
| Controls | Stop this heating | Ends the heating in progress without changing the preset |
| Sensor | Target | Present target |
| Sensor | Ignitions today | Attribute `total` |
| Sensor | Pellets burnt today | kg of the day, see its attributes below |
| Sensor | Pellets: level | Level of the hopper in %, with a level sensor |
| Configuration | Maintenance: cleaning done / service done | Resets the counter |
| Configuration | Pellets: hopper full / hopper empty | The present distance becomes 100 % / 0 % (with a level sensor) |
| Diagnostic | Heating rate | Average rise of whole cycles (°C/h) |
| Diagnostic | Maintenance: since cleaning / since service | Burning hours |
| Diagnostic | Stove memory: writes today | EEPROM writes of the day |
| Binary sensor | Stove alarm | On during an alarm; attributes `code`, `cause`, `display` |
| Binary sensor | Pellets: low level | With a level sensor; attributes `level_percent`, `stock_kg` |
| Diagnostic | Maintenance due | Cleaning or service due; attributes `cleaning_due`, `service_due` |
| Diagnostic | Stove unreachable | Stove unreachable or in an unknown state, after 15 min |
| Sensor | Pellets: energy | kWh of the pellets burnt, never reset; attribute `kwh_per_kg` |
| Diagnostic | Pellets burnt (total) | kg burnt, never reset |

The binary sensors are described in [Alerts](Alerts-windows-pellets-maintenance#problem-sensors-and-event), the energy
in [Pellets](Alerts-windows-pellets-maintenance#pellet-energy).

## Thermostat attributes

| Attribute | Meaning |
|---|---|
| `status` | What NovaLink is doing: Off, Comfort, Boost, Eco, Auto – day, Auto – night, Pre-heating, Away, Manual, Window open, Safety limit |
| `ignition_threshold` / `stop_threshold` | Present ignition and stop thresholds |
| `temperature_source` | Probe in use (room or stove) |
| `room_rise` / `needed_rise` | Real rise of the room and rise needed (°C/h), while working |
| `power_rates` | Expected rise of each measured level (°C/h) |
| `heating_rate` | Heating rate of whole cycles |
| `weak_fire` | Weak fire in progress |
| `ignitions_today` | Ignitions of the day |
| `period` / `period_until` | Day, night or pre-heat, and until when |
| `day_start` / `night_start` | Hours |
| `day_schedule` | The [schedule](Schedule) entity in use, if any |
| `preheat_start` / `preheat_until` | Foreseen start of the pre-heat / pre-heat running until |
| `preheat_strategy`, `preheat_power`, `preheat_max_power`, `preheat_rate` | Plan of the pre-heat |
| `preheat_correction` / `preheats_measured` | [Correction](Pre-heat) from the measured pre-heats / their number (6 at most) |
| `preset_target` / `target_temporary` | Target of the preset / target changed by hand |
| `boost_until` | End of the boost |
| `auto_away` | Automatic away in progress |
| `min_burn_until` / `min_off_until` | End of the minimum burn time / of the minimum off time |
| `ignition_blocked` | No more ignition attempt after failures |
| `window_open` | A window pauses the stove |
| `regulating`, `work_threshold` | With TERM: true when the contact is open (the stove modulates); threshold to go back to work |

`period`, `period_until`, `day_start`, `night_start`, `power_rates` and the `preheat_…` attributes only appear in
Auto.

## Attributes of *Pellets burnt today*

| Attribute | Meaning |
|---|---|
| `total_kg` | Total burnt |
| `burning_rate_kg_h` | Present consumption (0 when the stove is not in work) |
| `stock_kg` | Stock from the level (empty without a level sensor) |
| `hours_left` | Hours left at the present consumption (empty without stock or consumption) |
| `last_night_kg` | Pellets burnt during the last whole night in Auto |
| `night_need_kg` | Expected need for the night, 20 % margin included |

## Attributes of *Pellets: level*

| Attribute | Meaning |
|---|---|
| `distance_cm` | Present measured distance |
| `full_cm` / `empty_cm` | Distances that mean 100 % and 0 % |
| `calibrated` | True as soon as one of the two buttons was used. The other value then stays the starting one |
| `learnt_percent_h` | Consumption learnt per power, in % per hour |
| `learnt_kg_h` | The same in kg per hour, from the hopper capacity |
| `extra_kg_h` | What a power burns more than the measured power just below |
| `measures` | Number of measures per power |
| `stock_kg` | Stock: level × capacity |
| `capacity_kg` | Hopper capacity set |

## Diagnostics

The integration page lets you download the diagnostics: settings, state and what was learnt. Useful to understand a
behaviour or to report a problem.
