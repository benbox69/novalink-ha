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

As long as the day target is not reached, after each *delay between two changes*, NovaLink goes one level up when the
room is going to be late. It does not go down (except to respect the maximum power). No increase within 2 °C of the
maximum temperature.

**Target reached before the day starts**: NovaLink goes back to the *preferred power* at once (within the limits of
the stove and of the maximum power). The stove keeps heating and the room rises gently towards the stop threshold,
instead of overshooting before you wake up. From the start of the day, the normal Auto rules apply.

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

- it compares the real rise with the expected one, from the ignition (minus the 15 min of ignition, when they are
  counted) to the target, or to the start of the day;
- the median of the last 6 ratios corrects the expected rise of the next pre-heats, hence their starting time;
- each ratio is kept between 0.5 and 2.

A pre-heat is not measured when the power, the preset or a window changed meanwhile (for example a power raised
because the room was late), nor when the room gained less than 1 °C.

The thermostat shows the correction (`preheat_correction`, 1 without any measure) and the number of pre-heats
measured (`preheats_measured`). `preheat_rate` already includes the correction.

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
