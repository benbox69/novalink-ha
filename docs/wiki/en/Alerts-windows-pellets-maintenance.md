# Alerts, windows, pellets, maintenance

## Alerts

Choose one or several `notify` entities in *Configure → Alerts* (the mobile app, for example). Messages are in
English or French, according to the language of Home Assistant. Each alert is sent only once, until the situation is
back to normal. *Unreachable*, *Unknown state* and *No temperature* are only sent while the thermostat is on.

| Alert | When |
|---|---|
| Stove alarm | State code 8, 9 or 10; with the [cause](#cause-of-an-alarm) when the board publishes it |
| Failed ignition | The ignition never reaches work |
| Attempts stopped | Too many failures in a row: NovaLink stops trying |
| Stove unreachable | No stove state for 15 min (then "connected again") |
| Unknown state | A state NovaLink does not know, for 15 min |
| No temperature | No temperature for 15 min while the stove burns |
| Room sensor lost | Regulating on the stove probe for 15 min |
| Weak fire | Smoke clearly colder than usual for 20 min |
| Maximum temperature | The stove was stopped for safety |
| Frozen sensor | The temperature does not move while the stove works (Eco, Auto, Away) |
| Low pellet level | The hopper goes down to 20 % (adjustable); the message gives the level and the kg left |
| Not enough pellets for the night | In Auto, at night start (optional, see [Pellets](#pellets)) |
| Cleaning / service | The burning hours are reached |
| EEPROM budget | The daily write budget is reached |

### Cause of an alarm

Since version 2.17.0, the alarm alert gives the cause when the [NovaLink board](NovaLink-board) publishes the
`Alarm code` and `Display text` sensors (text of the stove display), on the same device as the stove state. NovaLink
finds them on its own: there is nothing to set.

Since version 2.19.6, the cause is read **from the display text first** (`MANQUE GRANULES`, `MANQUE ALLUMAGE`,
`SONDE FUMEE`), then from `Alarm code` when the display says nothing known. The X100 EVO keeps its former code after an
acknowledgement, so a new alarm could be read with the previous cause. These texts are those of a stove set to French;
in another language, only the code is used, with that risk.

The codes below were measured on an X100 EVO. The display texts are those of a stove set to French.

| `Alarm code` | Alert | What to do |
|---|---|---|
| 0x08 | Failed ignition (display `MANQUE ALLUMAGE`) | Empty hopper, pellets no longer coming down, dirty brazier or igniter: empty the brazier and fill the hopper |
| 0x10 | No more pellets (display `MANQUE GRANULES`, fire going out while working) | Fill the hopper and empty the brazier |
| 0x01 | Smoke probe (display `SONDE FUMEE`) | Check the probe and its connector |

- Then **acknowledge the alarm**: on the stove, or with the [button of the notification](#acknowledge-button). On the
  X100 EVO, switching the stove off and on from Home Assistant does not acknowledge an alarm in memory (code 9):
  tested on November 30.
- After a failed ignition, **empty the brazier before acknowledging**.
- At ignition, the stove cannot tell "no more pellets" from "no flame". An empty hopper can therefore give a failed
  ignition (seen on November 30).
- Any other code: the alert quotes the display text, when published. With neither cause nor text, it only gives the
  state code.
- When the [fire was weak](Adaptive-power) just before and the cause is "no more pellets" or unknown, the alert says
  so: probably no more pellets.
- A failed ignition ending in an alarm with a known cause sends **one** notification, the cause. The failure still
  counts among the attempts, except for "no more pellets" (since 2.19.3, see [Safety](Safety)).

### Acknowledge button

Since version 2.18.0, every alarm alert sent to a phone with the **Home Assistant mobile app** carries an
**Acknowledge** button.

> **Warning**: after a failed ignition, the brazier is full of pellets. Empty it **before** acknowledging.

- It needs a [NovaLink board](NovaLink-board) whose recent firmware publishes the `Acknowledge alarm` button. Without
  this button on the board, the notification stays plain.
- Other `notify` entities get the message without the button.
- This includes the "the fire had been weak" alert since 2.18.1.
- The board only acknowledges in the alarm states (8, 9 or 10). When the alarm is already over, the button does
  nothing; the logbook shows `Acknowledge from the notification: no alarm any more, nothing done`.
- After a press, the logbook shows `Alarm acknowledged from the notification`.

### Problem sensors and event

Since version 2.19.0, for your dashboards and automations, with notifications unchanged:

| Binary sensor | On when |
|---|---|
| Stove alarm | State code 8, 9 or 10. Attributes: `code`, `cause` (`no_ignition`, `no_pellets`, `smoke_probe` or empty), `display` |
| Pellets: low level | The low level alert is active (only exists with a level sensor) |
| Maintenance due | Cleaning or service due |
| Stove unreachable | The *unreachable* or *unknown state* alert is active: after 15 min, with the thermostat on. Short losses are ignored |

Every alert also fires the `novalink_alert` event, **even with no `notify` entity selected**:

| Data | Content |
|---|---|
| `entry_id`, `name` | The stove |
| `type` | The alert: `alarm`, `ignition_failed`, `ignition_blocked`, `unreachable`, `reachable`, `low_level`, `too_hot`, … |
| `text` | The message variant, for instance `alarm_no_pellets`; otherwise the same value as `type` |
| `title`, `message` | Title and text of the notification |

Trigger example, for alarms only:

```yaml
triggers:
  - trigger: event
    event_type: novalink_alert
    event_data:
      type: alarm
```

The message is then in `{{ trigger.event.data.message }}`.

## Open windows

Choose the opening sensors in *Configure → Open windows*. A window open for the *opening delay* (2 min) pauses the
stove:

- no ignition;
- stop as soon as the stove is in a stable state;
- resumes when the window closes.

The thermostat status becomes *Window open*.

## Pellets

Pellet follow-up relies on an optional **level sensor**: a sensor that measures the distance between the hopper lid
and the pellets (in m, cm or mm). Choose it in the *Pellet level* setting. NovaLink then adds the *Pellets: level*
sensor (in %) and the *hopper full* / *hopper empty* buttons.

The stock in kg comes from the level: level × *hopper capacity* (setting, 15 kg by default).

Without a level sensor, there is no stock and no pellet alert. Only the pellets burnt are estimated.

While the lid is open, the sensor sees farther: the level shown is wrong meanwhile.

**Calibration**

- Press the calibration buttons with the **lid closed**.
- Before calibration: 8 cm = 100 % and 68 cm = 0 % (23 cm is about 75 %). These are starting values, not measures of
  your hopper.
- Full hopper: press *Pellets: hopper full*. The present distance becomes 100 %.
- Empty hopper: press *Pellets: hopper empty*. The present distance becomes 0 %.
- The button is refused when the sensor gives no reading, or when full and empty are less than 5 cm apart.
- Changing the calibration only changes the level shown. What was learnt stays.

**Learnt consumption**

- NovaLink measures the drop of the level during a steady burn: 45 min to 2 h at the same power, stove in work, not
  modulated by the TERM contact. The level is read every minute, even when it does not change; at least 20 readings
  are needed. A longer burn gives several measures.
- Readings more than 2 cm away from their neighbours are left out (lid open for a few minutes). The drop is the
  median of the slopes between readings.
- When pellets are added during the measure, or when the lid stays open for long, the measure is refused.
- For each power, the value kept is the median of the last 12 measures.
- Once a power has 2 measures, a new one 2.5 times or more away from their median (above or below) is left out; the
  logbook says `left out (far from the usual)`. At start, NovaLink also removes the measures already kept that are
  that far from the median (from 3 measures on).

The results are in the [attributes of the level sensor](Entities-and-attributes). They are given in % per hour and in
kg per hour (from the hopper capacity).

### Pellets burnt

*Pellets burnt today* counts the pellets while the stove is in work (or cleans the brazier). While the TERM contact
makes it modulate, it counts as power 1.

The consumption used for the present power is:

1. the one learnt for this power;
2. otherwise, an estimate from the nearest measured power;
3. without any measure, or without a level sensor: 0.6 / 0.9 / 1.2 / 1.5 / 1.8 kg/h for powers 1 to 5.

### Pellet energy

Since version 2.19.0, two sensors count without ever going back to zero:

- *Pellets burnt (total)*, in kg;
- *Pellets: energy*, in kWh: the burnt kg × the *energy of a kg of pellets* (*Configure → Pellets*, 4.8 kWh/kg by
  default, an approximate value for EN plus A1 pellets).

This is the energy contained in the pellets, not the heat the room receives. It is an **estimate**: it comes from the
burnt kg computed above. The sensor suits the *Energy* dashboard of Home Assistant (with gas, or another source).

Since version 2.19.1, each kg is counted **with the value set when it burns**. A new setting only applies from then
on: the past total is never recomputed. The kg counted before 2.19.1 are converted once, with the value in place at the
first reading. The `kwh_per_kg` attribute gives the value set at the moment.

### Pellet alerts

Both need a level sensor.

- **Low level**: when the hopper goes down to 20 % (adjustable). It can come again once the level has risen more than
  5 points above the threshold.
- **Not enough pellets for the night** (off by default, *Night alert* setting): in Auto, at night start (or when
  switching to Auto during the night), if the stock is below what is needed until the end of the morning pre-heat.
  - Need = the larger of these two values, + 20 %: what the last whole night burnt, or the longest pre-heat (*maximum
    pre-heat*) at its starting power. With the pre-heat off, only the last night counts.
  - A night counts as whole when NovaLink followed it in Auto from night start until the morning.

## Maintenance

Burning hours are counted while there is a fire (states 3, 4, 5).

- *Maintenance: since cleaning* / *since service*: hours since the last one.
- Alert when the interval is reached (30 h and 1500 h by default).
- The *Maintenance: cleaning done* / *service done* buttons reset the counter.
