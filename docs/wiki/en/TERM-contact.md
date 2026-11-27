# TERM contact

> **Not tried on a real stove yet.** This page describes how it is meant to work.

## The problem without TERM

Without TERM, the stove alone decides when to modulate, from **its own probe**. In Comfort, Boost and Manual,
NovaLink can only write the target into the stove setpoint. Since the stove probe is warm, the stove modulates too
early and the room stays colder than the target.

## What the contact does

The TERM input of the stove normally takes a room thermostat. The NovaLink board drives it (terminal J4):

| Contact | Switch in Home Assistant | The stove |
|---|---|---|
| Closed | on | works |
| Open | off | modulates (minimum power) |

The stove heats when **its probe or the contact** asks for it. NovaLink therefore keeps the stove setpoint low
(*Stove setpoint with TERM*, 15 °C by default), written only once: changing a target writes nothing more into the
EEPROM.

## By preset

- **Comfort, Boost and Manual** then regulate on the **room sensor**: contact open at the target, closed again at
  *target − Comfort band* (0.5 °C by default).
- **Eco, Auto and Away** keep the contact closed: lighting and stopping do the regulation.
- **Off** and **open window** open the contact.
- At most one change of the contact every **5 minutes**.

## When Home Assistant stops

- The stove probe remains the backup: the stove heats at most up to the low setpoint.
- The NovaLink board opens the contact when the NovaLink heartbeat is lost (`novalink` component).
- With the STAND-BY mode of the stove enabled, a long opening shuts it down.

## Setup

*Configure → Stove entities → Thermostat demand (TERM)*: choose the switch of the board (`Thermostat demand`). Then,
in the **TERM contact** section, adjust the Comfort band and the low setpoint.
