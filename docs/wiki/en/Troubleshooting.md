# Troubleshooting

## Where to look

1. **The logbook** (Home Assistant *Logbook*, Thermostat entity): every ignition, stop, power change, EEPROM write and
   pre-heat start is recorded, with its reason.
2. **The thermostat attributes**: `status`, thresholds, `temperature_source`, `min_off_until`… (see
   [Entities and attributes](Entities-and-attributes)).
3. **The diagnostics** of the integration: settings, state and what was learnt.

## Common questions

### The stove does not light although it is cold

- Is the minimum off time running (`min_off_until`)?
- Is a window open (`window_open`)?
- Did NovaLink stop trying after failures (`ignition_blocked`)? Choosing a preset resumes.
- Is the maximum temperature reached (`status` = Safety limit)?
- Is the thermostat off?
- The EEPROM budget does not prevent lighting: it only prevents writing the setpoint and the power.

### The stove lit although the room is warm

Look at `temperature_source`: if it is the stove probe, the room thermometer had been lost for more than 10 min, or
was silent. NovaLink goes back to the thermometer as soon as it returns and stops the heating at the target.

### The room stays below the target in Comfort or Boost

Normal without the [TERM contact](TERM-contact): the stove modulates on its own probe, warmer than the room.

### The stove keeps heating after going back to Auto

In Auto, a heating goes up to the stop threshold. The *Stop this heating* button stops it at once without leaving
Auto.

### The pre-heat starts too early or too late

On the first days, NovaLink estimates the starting power from another level. It adjusts itself as measures come in
(see [Pre-heat](Pre-heat)). The Slow strategy starts earlier at a low power; Fast starts later at a high power.

### The Zigbee thermometer does not update

Its *reporting* is often set to 1 °C or one hour. See the recommended settings in [Room sensor](Room-sensor).

### A "weak fire" alert in Boost or Comfort

Fixed since version 2.12.0: the smoke watch is off while the stove modulates on its own.

### A wrong measure was learnt

A single measure does not count thanks to the median. If several measures are wrong (sensor moved, door left open),
disable the integration, fix its memory file in `.storage`, then enable it again. Do it carefully, with a backup.

## Known pitfalls

- Each short loss of the link sends the "maximum temperature" and "frozen sensor" alerts again if they were active.
  No effect on the stove.
- The X100 EVO sometimes publishes a code 223: it is a glitch, ignored.
