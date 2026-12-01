# Without a NovaLink board

NovaLink only talks to **Home Assistant entities**. The [NovaLink board](NovaLink-board) is therefore not required:
for instance, an ESPHome setup with the [`micronova`](https://esphome.io/components/micronova/) component can be
enough.

> NovaLink is developed with the NovaLink board, on an X100 EVO. This page describes what the code recognises; a plain
> `micronova` setup has not been tried with NovaLink.

## Hardware and ESPHome

Follow the [ESPHome page](https://esphome.io/components/micronova/) for the hardware, wiring and configuration. It
warns that the protocol is undocumented, that addresses and on/off may differ from one stove board to another, and
that you use the component at your own risk. Check the values read and every command on your stove **before** letting
NovaLink drive it.

## Entities found automatically

At setup, NovaLink fills in the four required entities when they carry the names of the ESPHome example:

| Role | Name in the ESPHome example | Type |
|---|---|---|
| On/off switch | `Stove on-off switch` | `switch` |
| Stove state | `Stove status` | `text_sensor` |
| Stove setpoint | `Thermostat temperature` | `number` |
| Temperature | `Room temperature` | `sensor` |

Since version 2.19.1, the **power level** (`Power level`, a `number`) is also found and kept, without showing on the
screen of the four entities. It must be on the same device, and the stove state you confirm must be the one found. It
is recommended: without it, no adaptive power and no quiet night.

- At least the switch and the stove state must be **on the same device**.
- Disabled entities, or entities already used by another stove in NovaLink, are skipped.
- The ESPHome state texts are understood.
- With other names, just select the entities by hand.

## To select by hand

After adding the integration, in *Configure → Stove entities*:

- **Power level**, when it was not found at setup (another name, or installed before 2.19.1).
- **Smoke temperature** (`Fumes temperature`): NovaLink then notices a weakening fire.

A [room thermometer](Room-sensor) and an outdoor temperature are still recommended.

## What is missing without the board

With the `micronova` component alone:

- **no protection when Home Assistant stops answering**: no heartbeat, no fallback setpoint. In Eco, Auto and Away,
  NovaLink sets the stove setpoint **high** so that it decides itself when to stop the stove. If Home Assistant goes
  down during a heating, the stove may therefore keep heating with that setpoint. Only its own safety features
  remain;
- no [TERM contact](TERM-contact) provided;
- no [alarm cause](Alerts-windows-pellets-maintenance#cause-of-an-alarm) and no
  [Acknowledge button](Alerts-windows-pellets-maintenance#acknowledge-button): the alarm is acknowledged on the stove.

NovaLink writes the setpoint and the power into the stove memory (EEPROM), which only takes a limited number of
writes. Its [daily budget](Safety) also applies without the board.
