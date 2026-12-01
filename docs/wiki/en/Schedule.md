# Detailed schedule

By default, the [Auto](Presets) preset has one *day start* time and one *night start* time, the same every day. Since
version 2.19.0, the **Day schedule** setting replaces them with a real schedule.

The rule is simple:

- **in a time slot** = day (day target);
- **outside a time slot** = night (night target).

The schedule does not change the temperatures: there are still two, those of the settings. The rest of Auto follows
it: the [pre-heat](Pre-heat) aims at the start of the next slot, and the quiet night and the "not enough pellets for
the night" alert follow the schedule. It only matters in Auto, except for the quiet night, which also applies to the
other presets (except Manual).

## Which tool

| Need | Tool |
|---|---|
| **Different hours depending on the day** (weekdays, Wednesday, weekend) | The **Schedule** helper of Home Assistant |
| The same hours every day, or you already use Scheduler | **Scheduler** (or the Schedule helper) |

NovaLink takes **one** schedule entity only. In Scheduler, a schedule has the same slots on all its days: different
weekend hours would need two schedules, hence two entities. Use the Schedule helper then.

## With the Home Assistant Schedule helper

Nothing to install.

1. *Settings → Devices & services → Helpers → Create helper* → **Schedule**.
2. Give it a name, for instance *Heating day*.
3. In the week grid, draw the slots where you want the **day temperature**. Each day can have its own slots, and
   several of them.
4. Select this schedule in NovaLink (see [below](#link-the-schedule-to-novalink)).

Example: on weekdays, 06:00 – 08:00 then 17:00 – 22:30; at the weekend, 08:00 – 23:00.

Outside a slot, the helper is off: this is the **night**. Off therefore does not bring the fixed times back.

## With Scheduler

Scheduler is made of two modules installed with HACS:
[scheduler-component](https://github.com/nielsfaber/scheduler-component) (the integration) and
[scheduler-card](https://github.com/nielsfaber/scheduler-card) (the card). Follow their pages: after the install,
restart Home Assistant, **add the Scheduler integration**, then add the card to a dashboard. Button names may change
from one version to another.

### An action that touches nothing

Scheduler asks for an action in each slot. NovaLink only needs the **hours**: give the slot an action without effect.

1. Create a **Toggle** helper (*input_boolean*), for instance *Heating slot*. Nothing else must use it.
2. Allow it in the card if it does not show up (card editor, or YAML):

```yaml
type: custom:scheduler-card
include:
  - input_boolean.heating_slot
```

> **Do not** choose an action on the NovaLink thermostat for these slots. Choosing a preset turns NovaLink back on,
> cancels a temporary target and leaves Away.

### Create the schedule

1. In the card, **add item**.
2. Choose *Heating slot* and the "turn on" action.
3. Choose the days: *Every day*.
4. For several slots a day, use the **time scheme**: the day is cut into slices with the **+** / **−** buttons and
   the markers you drag.
5. Give the action **to the day slices only**. Night slices stay **without an action**: a slice with an action,
   whatever it is, counts as **day**.
6. Give it a name (in the options) and save.

The slots need a **start and an end time**. A single time only gives a one-minute slot.

> **Mind the unselected days**: a day that is not in the schedule has no slot. It therefore stays **night all day**.
> With *Workdays* only, the whole weekend is at the night temperature.

Scheduler creates a `switch.schedule_…` entity: this is the one to select in NovaLink.

- Schedule **disabled** (switch off) or unavailable: NovaLink goes back to the fixed times of the settings.
- Handy for holidays: disable it, with nothing to change in NovaLink.

## Link the schedule to NovaLink

*Configure → Day and night → **Day schedule***: select the Schedule helper or the Scheduler switch.

- *Day starts at* and *Night starts at* are still useful: they take over when the schedule does not answer.
- In Auto, the `day_schedule` attribute of the thermostat gives the entity in use, `period` says day, night or
  pre-heat, and `period_until` gives the next change. The `day_start` and `night_start` attributes remain the fixed
  times.

**Tip**: avoid short gaps between two slots. After a stop, the stove cleans its brazier then waits for the *minimum
off time*: a one-hour gap saves little and may add an ignition.

## Schedule presets with Scheduler

Scheduler can also act on the NovaLink thermostat, with or without a day schedule: for instance switch to **Away** in
the morning and back to **Auto** in the afternoon. Add `climate.…` (your NovaLink thermostat) to the card, then
choose the action that sets the preset.

Good to know:

- Choosing a preset **turns NovaLink back on** if it was off. To avoid this, add a condition in Scheduler: the
  thermostat is on *Heat*. The card page says the condition is only checked when the action is due.
- With a time scheme, Scheduler **runs the action of the current slot again** after a Home Assistant restart, or when
  the schedule is edited or enabled again. A choice made by hand in between is then replaced.
- A **temperature** scheduled outside Manual is **temporary**: it goes away when the stove stops, on a preset change
  and, in Auto, at the day ↔ night change (see [Presets](Presets)). It is refused while NovaLink is off. It is
  therefore not a good way to build a temperature schedule.
