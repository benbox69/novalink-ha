# Settings

All settings are in *Settings → Devices & services → NovaLink → Configure*, grouped in sections. A changed value
applies without restarting Home Assistant.

## Stove entities

| Setting | Role | Required |
|---|---|---|
| On/off switch | Lights and stops the stove | yes |
| Room temperature sensor | Temperature the presets regulate on | yes |
| Stove probe | Backup when the room sensor is elsewhere; also used for the maximum temperature and the stove setpoint | no |
| Stove state | Text or Micronova code | yes |
| Stove setpoint | Internal thermostat of the stove (written into its EEPROM) | yes |
| Power level | 1 to 5 (EEPROM) | no, but recommended |
| Presence | `zone.home`, a person or a group, for automatic away | no |
| Thermostat demand (TERM) | Contact wired to the TERM input of the stove, see [TERM contact](TERM-contact) | no |
| Outdoor temperature | Learns how the house loses heat | no |
| Smoke temperature | Spots a weak fire | no |
| NovaLink heartbeat | Number of the board, written every minute | no |
| Pellet level | Distance from the hopper lid to the pellets (m, cm or mm), see [Pellets](Alerts-windows-pellets-maintenance) | no |

## Targets

| Preset | Default |
|---|---|
| Comfort | 21 °C (whole degrees) |
| Eco | 19.5 °C |
| Auto – day | 20 °C |
| Auto – night | 17 °C |
| Away | 14 °C |
| Boost | 23 °C (whole degrees) |

## Regulation

| Setting | Default | Meaning |
|---|---|---|
| Auto – delta below / above | 1.5 / 1.5 °C | Lights at target − delta, stops at target + delta |
| Eco – deltas | 2 / 2 °C | Same in Eco |
| Away – deltas | 2 / 2 °C | Same in Away |
| Stove probe margin | 5 °C | With a room sensor: the stove setpoint stays higher, so that the stove does not modulate on its own |
| Minimum burn time | 30 min | No stop on the threshold before it (unless the room is 1 °C over the threshold) |
| Minimum off time | 30 min | No new ignition before this time after a stop (spares the igniter) |

Example: Auto day at 20 °C with 0.5 below and 1.5 above → lights at 19.5 °C, stops at 21.5 °C. The wider the band,
the fewer the ignitions.

## Safety

| Setting | Default | Meaning |
|---|---|---|
| Maximum temperature | 28 °C | In every preset: stop, then no ignition until 1 °C below |
| Silent room sensor | 240 min | Without any reading for this long, regulates on the stove probe (0 = never) |
| Frozen sensor alert | 240 min | Alert when the temperature does not move at all while the stove works (0 = never) |
| Failed ignitions allowed | 2 | After this many failures in a row, NovaLink stops trying |

## TERM contact

Used only when a *Thermostat demand* is set.

| Setting | Default | Meaning |
|---|---|---|
| Comfort band | 0.5 °C | Comfort, Boost and Manual: modulation at the target, back to work this much below |
| Stove setpoint with TERM | 15 °C | Keep it low: the stove heats when its probe **or** the contact asks for it |

## Day and night

| Setting | Default | Meaning |
|---|---|---|
| Day starts at | 07:00 | End of the Auto night and of the quiet night |
| Night starts at | 22:30 | |
| Day schedule | none | Optional: replaces both times with a [schedule](Schedule) |
| Pre-heat | yes | See [Pre-heat](Pre-heat) |
| Maximum pre-heat | 120 min | Never earlier than this before the day starts |
| Pre-heat strategy | Fast | Slow, Medium or Fast: starting power, hence starting time |

## Adaptive power

| Setting | Default | Meaning |
|---|---|---|
| Adaptive power | yes | See [Adaptive power](Adaptive-power) |
| Preferred power | 1 | Starting power as long as NovaLink does not know which one is enough; never below it |
| Maximum power | 5 | Never above it |
| Delay between two changes | 30 min | Measuring window and minimum delay between two power changes |
| Time to warm up | 3 h | The power is chosen to reach the stop threshold within this time |

## Quiet night

| Setting | Default | Meaning |
|---|---|---|
| Quiet night | yes | Caps the power between night start and day start |
| Maximum power at night | 2 | |

## Boost and away

| Setting | Default | Meaning |
|---|---|---|
| Boost duration | 120 min | Then back to the previous preset |
| Automatic away | yes | Switches to Away when the house is empty (needs a *Presence*) |
| Away delay | 15 min | The house must stay empty this long |

## Open windows

| Setting | Default | Meaning |
|---|---|---|
| Windows and doors | none | Opening sensors that pause the stove |
| Opening delay | 2 min | The window must stay open this long before the pause |

## Pellets

The alerts and the stock in kg need a [level sensor](Alerts-windows-pellets-maintenance).

| Setting | Default | Meaning |
|---|---|---|
| Hopper capacity | 15 kg | Pellets in the full hopper: turns the level into kg |
| Low level alert | 20 % | Alert when the hopper goes down to this level |
| Night alert | no | In Auto, at night start, alert when the hopper will not last until the morning |
| Energy of a kg of pellets | 4.8 kWh/kg | For the [Pellets: energy](Alerts-windows-pellets-maintenance#pellet-energy) sensor |

## Maintenance

| Setting | Default | Meaning |
|---|---|---|
| Cleaning every | 30 h | Burning hours between two cleanings |
| Service every | 1500 h | Chimney sweeping, service |

## Alerts

*Notifications*: the `notify` entities that receive the alerts (the mobile app, for example). Messages are in the
language of Home Assistant. See [Alerts, windows, pellets, maintenance](Alerts-windows-pellets-maintenance).

## Stove EEPROM

| Setting | Default | Meaning |
|---|---|---|
| EEPROM writes per day | 20 | Setpoint and power are stored in the EEPROM: NovaLink writes no more beyond this |
