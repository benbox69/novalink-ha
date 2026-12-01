# Presets

NovaLink is a thermostat: *Off* or *Heat*, and a preset. Choosing a preset while NovaLink is off turns it on.

Two families of presets:

- **Band presets** (Eco, Auto, Away): NovaLink lights at *target − delta below* and stops at *target + delta above*.
  In between, the stove heats at the chosen power.
- **Presets regulated by the stove** (Comfort, Boost, Manual): the stove stays on and modulates on its own around the
  target. Without the TERM contact, **its own probe** decides (see below).

## Eco

One target and one band (2 °C on each side by default).

## Auto

Like Eco, with a **day** target and a **night** target. When the night starts, the target goes down and the stove
stops at the night threshold. Before the day, the [pre-heat](Pre-heat) starts early enough to reach the day target
on time.

For different hours depending on the day, see the [detailed schedule](Schedule).

## Away

Like Eco, with a low target (14 °C by default).

- **Automatic**: with a *Presence* entity, NovaLink switches to Away when the house has been empty for the *away
  delay*, and goes back to the previous preset on return.
- **By hand**: an Away chosen by hand is never undone by someone coming back.

## Comfort

The stove stays on and regulates on its target (whole degrees). Without TERM, NovaLink writes the target into the
stove setpoint, and the stove modulates on **its probe**, which is close to the stove: the room may be colder than
the target.

## Boost

A temporary, warmer Comfort (23 °C by default) for the *boost duration*, then back to the previous preset.

## Manual

You choose the target **and** the power (the fan setting of the thermostat, named *Power*, 1 to 5, only present in
this preset and with the *Power level* entity). The stove stays on and regulates. No adaptive power and no quiet
night. Both choices are remembered; leaving Manual restores the previous power. Windows, automatic away, alerts and
the EEPROM budget still apply.

**Settings made on the stove** (since 2.17.2): in Manual, a power or a setpoint changed on the stove panel becomes
your choice. The thermostat shows it (*Power* or target), and NovaLink no longer writes the former value back.

- The logbook shows `Power N set on the stove: kept in Manual` or `Setpoint N °C set on the stove: kept in Manual`.
- Any change NovaLink did not write itself counts, for instance also a change made directly on the entities of the
  board.
- The setpoint is only taken over **without** a [TERM contact](TERM-contact). With TERM, the stove setpoint belongs
  to NovaLink; the power is always taken over.
- A change made while Home Assistant is stopped or restarting is not taken over.

## Quiet night

Option for every preset except Manual: the power is capped (2 by default) between night start and day start. With
adaptive power, the pre-heat ignores it.

## Target changed from the thermostat

Outside Manual, a target changed with the + / − buttons is **temporary**. The target of the settings comes back:

- when the preset changes (choosing the same one again also cancels it);
- when NovaLink is turned off;
- when the stove goes out (end of the cycle);
- in Auto, between day and night.

The `target_temporary` attribute of the thermostat shows a temporary target.

## *Stop this heating* button

Ends the heating in progress **without changing the preset** (a Boost ends too).

- In Auto, Eco and Away, the stove lights again as usual at the ignition threshold.
- In Comfort and Manual, it lights again after the minimum off time.
- During a brazier cleaning, the stop waits until the stove is back in work.

Example: you went to Boost then back to Auto; the stove would carry on up to 21.5 °C. The button stops it at once,
and Auto takes over.

## Thermostat off

*Off* stops the stove (in work or standby) and NovaLink does not light it again. NovaLink stays active: it still
sends the heartbeat to the board and watches the stove. Turning the thermostat off **during the ignition** also stops
the stove, 30 s later (a tap corrected at once changes nothing).
