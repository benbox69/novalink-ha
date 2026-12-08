# Safety

The stove keeps all its original safety features. NovaLink and the board add more.

## In NovaLink

### Never stop at the wrong time

- NovaLink only stops the stove on its own in **work (4)** or **standby (7)**. Never during the ignition, a brazier
  cleaning or the final cleaning.
- Exceptions during the ignition (1 to 3): the *Stop this heating* button, or the thermostat turned off (30 s later,
  so that a tap corrected at once changes nothing).
- At most one on/off command every **3 minutes**.

### Spare the igniter and the brazier

- **Minimum off time** (30 min) after the complete stop before a new ignition.
- **Out of an alarm** (since 2.17.1): once the alarm is acknowledged, the minimum off time counts from the **start of
  the alarm**, since the stove has been stopped from then on. After a long alarm, there is therefore no more waiting
  once the stove is off. The logbook shows `Alarm acknowledged`. If Home Assistant restarted during the alarm, the
  time counts from the stop.
- **"No more pellets" alarm** (since 2.19.3, with the [alarm cause](Alerts-windows-pellets-maintenance#cause-of-an-alarm)):
  when the stove runs its final cleaning after the acknowledgement, NovaLink may light it again **as soon as that
  cleaning ends**. When it goes straight back to off, without cleaning, the whole minimum off time applies, from the
  acknowledgement.
  Since 2.19.5, the cause is read during the alarm and kept until the acknowledgement: the rule also works with a board
  that clears its alarm code at that moment, or publishes it a little after the state.
- **Minimum burn time** (30 min) before a stop on the threshold, unless the room is 1 °C over it.
- **Failed ignitions**: after 2 failures in a row, NovaLink stops trying (pellets would pile up in the brazier) and
  warns you. Choosing a preset resumes. These do not count: an ignition stopped from Home Assistant, nor, once in a
  row, one cut within the first 5 minutes without alarm (stop on the stove panel), nor an ignition stopped by the stove for "no more
  pellets". When the cause only comes after the alarm started, the failure already counted is taken back (since
  2.19.6); the logbook shows `Ignition stopped by the stove: no pellets (not counted as a failure)`. The failure
  notification may already have been sent.

### Maximum temperature

28 °C by default, in **every** preset, Manual included. The hotter of the room sensor and the stove probe counts. The
stove is stopped and does not light again until 1 °C below.

### Suspicious sensor

- Alert when the temperature does not move at all for 4 h while the stove works (Eco, Auto, Away).
- Lost or silent room sensor: see [Room sensor](Room-sensor).

### Stove memory (EEPROM)

The setpoint and the power are written into the EEPROM of the stove, which wears with each write.

- Written only when the value changes, at most once a minute per value.
- Daily budget: 20 writes by default (*Stove memory: writes today* sensor).
- A setpoint is only written after 30 s without change: several taps on + / − cost one write.
- Switching between day and night never rewrites the setpoint; during a heating, the power goes up one level at a
  time.
- A value the stove did not keep is written again after 1 min, 10 min, then every hour.
- Each write is recorded in the logbook.

### Doubtful data

- A state code outside 0–10 is a glitch of the link: ignored.
- Stove entities unavailable: no action, alert after 15 min.
- The values sent stay within the limits of the entities (power, setpoint).

## In the NovaLink board

The board protects the stove **even without Home Assistant**. It never lights the stove. Its only write into the
stove EEPROM is the fallback setpoint.

| Protection | Default | When |
|---|---|---|
| Maximum temperature | 30 °C at the stove probe | Always |
| *Fallback setpoint* | 22 °C | After 10 min without a NovaLink heartbeat |
| Stop when NovaLink and the stove probe are lost | – | After 10 min of each, in work or standby |

### Fallback setpoint

After 10 min without a NovaLink heartbeat, the board does not stop the stove. It:

- lowers the stove setpoint to the *Fallback setpoint* (setting of the board, 22 °C by default), only when the stove
  setpoint is higher: it never raises it;
- makes at most 3 attempts, 3 min apart, then leaves the setpoint as it is;
- opens the TERM contact;
- lets the stove regulate on its own.

*Last protection* then shows `Fallback setpoint: NovaLink lost`. When NovaLink is back, it writes the setpoint again
if its regulation asks for another one.

### Good to know

- The protections linked to the loss of NovaLink only arm after the **first heartbeat ever received**. A board used
  without the integration only applies the maximum temperature.
- The maximum temperature and the "NovaLink and probe lost" stop only act in work (4) or standby (7).
- When the link with the stove comes back, the board waits 2 min before acting on a lost heartbeat.
- The *Protection without NovaLink* switch disables the fallback setpoint and the "NovaLink and probe lost" stop. The
  maximum temperature stays active.

See [NovaLink board](NovaLink-board).

## Who does what

| | Board | NovaLink |
|---|---|---|
| Maximum temperature | stop at 30 °C (stove probe) | stop at 28 °C, no ignition until 1 °C below |
| Home Assistant lost | stove setpoint lowered to 22 °C after 10 min | – |
| Never a stop during ignition or cleaning | yes | yes (unless you ask for the stop) |
| Failed ignitions | – | no more attempt after 2 |
| Minimum off time, minimum burn time | – | yes |
| EEPROM writes | limit per 24 h | 20 per day |
