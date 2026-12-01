# NovaLink – Home Assistant integration

🇫🇷 [Version française](Accueil)

NovaLink drives a **Micronova** pellet stove from Home Assistant. It is the companion of the NovaLink board, but it
works with any interface that publishes the stove entities in Home Assistant (ESPHome, for example).

It replaces the internal thermostat of the stove with a real thermostat:

- it lights and stops the stove according to the room temperature, with presets (Comfort, Eco, Auto, Away, Boost,
  Manual);
- it chooses the power on its own, to heat strong and short rather than weak and long;
- it learns how your house warms up and cools down, and gets the room ready before you wake up;
- it protects the stove: never a stop during the ignition, a minimum off time, a spared stove memory, a maximum
  temperature;
- it warns you: alarm, failed ignition, stove unreachable, pellets, maintenance.

## Pages

| Page | Content |
|---|---|
| [Installation](Install) | What you need, install, first setup |
| [Settings](Settings) | Every setting, with its default |
| [Presets](Presets) | Comfort, Eco, Auto, Away, Boost, Manual, quiet night, *Stop this heating* button |
| [Detailed schedule](Schedule) | Different hours depending on the day: Schedule helper or Scheduler |
| [Room sensor](Room-sensor) | Regulate on a thermometer of the room rather than on the stove probe |
| [Adaptive power](Adaptive-power) | How the power is chosen and what NovaLink learns |
| [Pre-heat](Pre-heat) | The right temperature at wake-up time |
| [TERM contact](TERM-contact) | Let NovaLink alone decide when the stove modulates |
| [Safety](Safety) | What NovaLink and the board do to protect the stove |
| [Alerts, windows, pellets, maintenance](Alerts-windows-pellets-maintenance) | Notifications and follow-up |
| [Entities and attributes](Entities-and-attributes) | What NovaLink creates in Home Assistant |
| [NovaLink board](NovaLink-board) | What the board publishes, and the NovaLink heartbeat |
| [Without a NovaLink board](Without-NovaLink-board) | An ESPHome `micronova` setup: what works and what is missing |
| [Troubleshooting](Troubleshooting) | Common questions, where to look when something is surprising |

## How it works

```
 room thermometer ────────┐
 outdoor temperature ─────┤                   ┌─► on / off
 smoke, stove state ──────┼──►  NovaLink  ────┼─► power (1 to 5)
 presence, windows ───────┘   (thermostat)    ├─► stove setpoint
                                              ├─► TERM contact (optional)
                                              └─► heartbeat to the board
```

The stove keeps its own safety features. NovaLink only sends it the orders you would give on its panel: light,
stop, change the power or the setpoint.

## Current limitations

- **Micronova** stoves only: NovaLink reads the Micronova state codes (0 off… 4 work… 8–10 alarms).
- Developed on an **Extraflame / Micronova X100 EVO**. On other boards, the meaning of some alarm codes may differ.
- The TERM contact has not been tried on a real stove yet.
- The pellet level assumes a hopper of constant section (level proportional to the distance).
- The pellet stock and alerts need a level sensor. Without it, the pellets burnt are estimated from the power.
