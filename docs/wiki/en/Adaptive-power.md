# Adaptive power

The idea: **heat strong and short** rather than weak and long. NovaLink chooses the lowest power that reaches the
goal within the *time to warm up* (3 h by default).

- In Eco, Auto and Away, the goal is the **stop threshold**.
- In Comfort and Boost (regulated by the stove), the goal is the **target**.
- In Manual, there is no adaptive power: you choose.

It needs the *Power level* entity.

## At each ignition

In Eco, Auto and Away, NovaLink starts from the *preferred power*, or higher when the missing degrees, the outdoor
temperature and the time to warm up ask for it. Never below the preferred power.

A level never measured is estimated from the nearest one (each level brings about 20 % of power 1 more). NovaLink
tries at most one level above what was already measured (or preferred).

In Comfort and Boost, it keeps the current power at ignition, then adjusts it while heating.

## While heating

After each *delay between two changes*, NovaLink compares the real rise of the room with the rise needed to be on
time. When it is too slow (below 90 %), it goes one level up.

It does not go back down before the end of the heating: a short heating at a high power is better than a long one.
The exceptions: Comfort and Boost go down once the target is reached, the [pre-heat](Pre-heat) goes back to the
preferred power when the day target is reached early, and Auto does the same during the day.

**Auto, daytime** (since 2.16.1): as soon as the room reaches the day target, often just after a pre-heat, NovaLink
goes back to the *preferred power* **at once**, without waiting for the delay between two changes. While the room is
at the target or above, it does not raise the power again. The rest of the rise, up to the stop threshold, is done
gently.

Limits always apply: *maximum power*, quiet night, and no increase within 2 °C of the maximum temperature.

## What NovaLink learns on its own

### How the house loses heat

When the stove has been off for an hour, NovaLink measures how fast the room cools down, and compares it with the
difference with the outdoor. It deduces a loss coefficient (°C/h lost per °C of difference). This needs an *outdoor
temperature*.

### What each power brings

After 15 min of work at one power, NovaLink measures the rise of the room over at least 40 min. It adds back the
losses of that moment: the measure is then valid whatever the weather. A cold day therefore starts at a higher power.

- A level needs **3 measures** before it is used.
- Only the **last 12** count, through their **median**: an odd measure (an open door, the sun) changes nothing.
- Measures only in Eco, Auto and Away (in Comfort, Boost and Manual the stove modulates on its own). None during a
  weak fire or with a window open.
- Without an outdoor temperature, NovaLink learns the plain rise of each level.

The `power_rates` attribute of the thermostat shows the expected rise of each measured level (°C/h).

### The usual smoke temperature

With a *smoke temperature*, NovaLink learns the usual difference between smoke and room at each power, after 30 min
of steady work. When the smoke drops well below it (85 % of the usual difference) for 20 min, the fire is weakening,
often for lack of pellets or because of a dirty brazier: alert, no power increase, and nothing is learnt meanwhile.

This watch is off while the stove modulates on its own (without TERM: Comfort, Boost, Manual, or its probe above its
setpoint; with TERM: contact open): colder smoke is normal then.

### The overall heating rate

The *Heating rate* sensor gives the average rise of whole cycles, ignition included. It is used as long as no level
has been measured.

## Without adaptive power

The power stays the one chosen on the stove. The quiet night caps it at night and restores it in the morning.
