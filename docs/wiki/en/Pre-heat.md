# Pre-heat

In Auto, the pre-heat lights the stove before the day starts, so that the room is at the **day target when the day
starts**.

## When it starts

```
start = day start − (day target − room) / expected rise − 15 min of ignition
```

- Never earlier than the *maximum pre-heat* before the day starts.
- Only when at least 0.5 °C is missing.
- It lights at once, without waiting for the night ignition threshold.

The foreseen time moves during the night: the more the room cools down, the earlier it gets. The thermostat shows it
in `preheat_start`, with the power (`preheat_power`) and the expected rise (`preheat_rate`). The calculation is
written in the logbook when the pre-heat starts.

## Night heating close to the pre-heat

After a stop, the stove has to finish its cleaning and then wait for the *minimum off time*. It could therefore light
again too late. Since version 2.16.0: when the stove is in work or standby during the night, and the foreseen
pre-heat is due in less than *minimum off time + 30 min* (1 h with the default settings), NovaLink **goes straight
into the pre-heat**. The target becomes the day target at once, and the stove does not stop at the night threshold.
This can start earlier than the *maximum pre-heat*.

Since version 2.16.1, to foresee this pre-heat, NovaLink starts from the temperature the room **will have once it has
cooled down** over that same time, with the stove off. It uses [how the house loses heat](Adaptive-power) and the
difference with the outdoor. A room that is still warm would otherwise give a pre-heat foreseen too late. Without an
*outdoor temperature*, it starts from the present temperature.

Example of November 28, before this change: stop at 05:03 on the night threshold, pre-heat due at 05:32. The minimum
off time only let the stove light at 05:59: day target reached 6 min late, and one ignition more.

Example of November 29, before 2.16.1: at the 04:29 stop, the pre-heat seemed due at 05:42. Once the room had cooled
down, it was due at 05:14: one ignition more.

## Strategy

The strategy sets the starting power, hence the starting time:

| Strategy | Starts at | Can climb up to |
|---|---|---|
| Slow | power 1 | 3 |
| Medium | power 2 | 4 |
| Fast (default) | power 3 | 5 |

The *maximum power* always applies; the quiet night does not.

The strategy needs the *Power level* entity and adaptive power. Without them, the pre-heat does not choose the power,
and the quiet night still caps it.

## During the pre-heat

Since version 2.19.0, a pre-heat that begins on a stove **already burning** for the night takes its planned power at
once, when the current power is lower.

As long as the day target is not reached, after each *delay between two changes*, NovaLink goes one level up when the
room is going to be late. It does not go down (except to respect the maximum power). No increase within 2 °C of the
maximum temperature.

**Target reached before the day starts**: NovaLink goes back to the *preferred power* at once (within the limits of
the stove and of the maximum power). The stove keeps heating and the room rises gently towards the stop threshold,
instead of overshooting before you wake up. From the start of the day, the Auto rules apply: see
[adaptive power](Adaptive-power) for the end of the rise.

Only real readings count (less than 10 min old). A value repeated by the thermometer only counts after 2 min: some
send the former value again just before the new one.

## Expected rise

It is the rise learnt for the starting power, with the present outdoor temperature (see
[Adaptive power](Adaptive-power)). As long as this power has fewer than 3 measures, it is estimated from the nearest
level. As long as no level is measured, it is the heating rate of whole cycles. Since that one already includes the
ignition, the 15 min are then not added.

On the first mornings, the pre-heat may therefore start too early or too late. It adjusts itself as measures come in.

### Correction from past pre-heats

A cold room warms up faster than during steady work, which is where the learnt rises come from. Since version 2.15.0,
NovaLink therefore also measures each pre-heat:

- it compares the real rise with the expected one, at the starting power;
- the measure starts at the ignition (minus the 15 min of ignition, when they are counted). When the stove already
  burns, it starts when the pre-heat begins, without removing those 15 min;
- it ends at the target, at the start of the day or at the **first power change** (before version 2.16.0, a power
  change cancelled the measure);
- the median of the last 6 ratios corrects the expected rise of the next pre-heats, hence their starting time;
- each ratio is kept between 0.5 and 2.

A pre-heat is not measured when the preset changes, NovaLink is turned off or a window opens meanwhile, nor when the
room gained less than 0.8 °C (or when the measure lasts less than 15 min).

The thermostat shows the correction (`preheat_correction`, 1 without any measure) and the number of pre-heats
measured (`preheats_measured`). `preheat_rate` already includes the correction.

Since version 2.19.0, a pre-heat that did not run at its planned power is not measured either; the logbook shows
`Pre-heat not measured (power N instead of M)`.

### Real example (November 26)

- During the night the room went down to 17.9 °C, with 7 °C outside; day target 20 °C at 07:30.
- Power 3 had a single measure: NovaLink estimated it from power 2, at 0.85 °C/h.
- Start at 04:46, target reached at 06:14: 1 h 16 too early. The real rise was close to 1.9 °C/h at first.
- That same morning, NovaLink learnt power 3 (median 1.16 °C/h). The calculation for the next day gave a start about
  40 min later.
- The room was at 20 °C at 06:14 and the stove carried on at power 3: 21.5 °C at 07:30. The return to the preferred
  power once the target is reached comes from that morning (version 2.13.0).
- The next day (November 27), the room rose by 1.75 °C/h at power 3 from 17.1 °C, instead of the 1.14 expected: 20 °C
  reached 52 min too early. The correction from past pre-heats comes from there.
