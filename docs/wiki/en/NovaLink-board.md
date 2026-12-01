# NovaLink board

NovaLink only talks to **Home Assistant entities**. Any firmware that publishes them will do. With the NovaLink board,
the entities are found automatically at the first setup.

For another setup, see [Without a NovaLink board](Without-NovaLink-board).

## Entities read or written

| Role | Name looked for | Required |
|---|---|---|
| On/off switch | `Stove`, `Stove on/off`, `Poêle marche-arrêt` | yes |
| Stove probe | `Room temperature`, `Température ambiante` | yes |
| Stove state | `Stove state (code)`, `Stove state`, `État du poêle (code)`, `État du poêle` | yes |
| Stove setpoint | `Thermostat setpoint`, `Consigne thermostat` | yes |
| Power level | `Power level`, `Niveau de puissance`, `Puissance` (found at setup since 2.19.1) | no |
| TERM contact | chosen by hand: `Thermostat demand` | no |
| Heartbeat | chosen by hand: `Heartbeat` (`NovaLink heartbeat` before the `novalink` component) | no |

The power and setpoint limits are read from the `min` / `max` attributes of the numbers.

## Micronova state codes

| Code | State |
|---|---|
| 0 | Off |
| 1 | Start |
| 2 | Pellet loading |
| 3 | Fire present |
| 4 | Work |
| 5 | Brazier cleaning |
| 6 | Final cleaning |
| 7 | Standby |
| 8 | Alarm in progress |
| 9 | Alarm in memory (to acknowledge on the X100 EVO; failed ignition on other boards) |
| 10 | Alarm |

Codes 8 and 9 do not tell the cause. The recent firmware also publishes `Alarm code`, `Alarm` and `Display text`
(text of the stove display). Since version 2.17.0, NovaLink reads `Alarm code` and `Display text` to give the
[cause in the alert](Alerts-windows-pellets-maintenance#cause-of-an-alarm).

It also publishes the `Acknowledge alarm` button, which only acts in states 8, 9 and 10. NovaLink uses it for the
[Acknowledge button](Alerts-windows-pellets-maintenance#acknowledge-button) of the notification.

## The NovaLink heartbeat

- Every minute, NovaLink writes into the `Heartbeat` number of the board the temperature it regulates on (to 0.1 °C).
  This is RAM, not the EEPROM.
- It sends it even when the thermostat is off. It does not send it when it has no temperature at all: the board then
  takes over.
- After 10 min without a heartbeat, the board lowers the stove setpoint to its fallback setpoint (22 °C by default)
  and lets the stove regulate (see [Safety](Safety)).
- The `Integration link` binary sensor of the board (formerly `NovaLink`) is only true after a real heartbeat.

## Protection in the board

The protection is in the `novalink` ESPHome component of the board. The board also opens its TERM contact when
NovaLink is lost.

Firmwares **without** this component used a former ESPHome package (obsolete, no longer maintained). After 10 min
without a heartbeat, it **stopped** the stove at 24 °C instead of lowering the setpoint.

## Good to know

- When the stove does not answer, the board publishes unknown values; NovaLink then does nothing and warns after
  15 min.
- The entities of the board itself (heartbeat, protection, TERM) stay available even when the stove does not answer.
- NovaLink never reads the on/off switch: only the stove state counts.
