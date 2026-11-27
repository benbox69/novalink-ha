# Room sensor

The probe of a stove is inside the stove or right next to it: it follows the stove more than the room. A thermometer
placed in the room, away from the stove, gives the temperature you actually live in.

## Setup

- *Room temperature sensor*: the thermometer of the room.
- *Stove probe*: the probe of the stove (`Room temperature` on the NovaLink board).

Eco, Auto and Away then regulate on the room. Comfort, Boost and Manual still regulate on the stove probe, unless the
[TERM contact](TERM-contact) is used.

## What NovaLink does with two probes

- **Higher stove setpoint** (Eco, Auto, Away), so that the stove does not modulate on its own probe. It must stay
  above *stop threshold + 1 °C + stove probe margin* (5 °C by default). NovaLink only writes it when it is too low;
  it then sets the value that suits every target of these presets. This does not apply with the TERM contact (low
  setpoint). In Comfort, Boost and Manual without TERM, the setpoint is the target, without margin.
- **Maximum temperature**: the hotter of the two probes counts.
- **Lost sensor**: when the thermometer stops answering (unavailable), its last value holds for **10 minutes**. Then
  the stove probe replaces it. A short cut therefore changes nothing.
- **Silent sensor**: without any reading for the *Silent room sensor* time (240 min by default), same thing.
- **Sensor back**: NovaLink returns to the thermometer at once. A heating started on the stove probe stops at the
  target (not at the stop threshold) as soon as the room is there.
- **Sudden jump**: a change of more than 2 °C at once waits 30 min before it is trusted.
- **When Home Assistant starts**: NovaLink waits up to 10 min for the thermometer before deciding anything, so as not
  to light on the stove probe by mistake.

## Changing thermometer

Replacing a room thermometer with another one **keeps what was learnt**: the measures stay, and are refined. Going
from the stove probe to a room thermometer (or back) starts from scratch, since the rates are unrelated.

## Setting up a Zigbee thermometer

Many thermometers only report when the temperature moves by 1 °C, or once an hour. That is too little for NovaLink.

With Zigbee2MQTT, set the temperature *reporting*:

| | Recommended value |
|---|---|
| Minimum change | 10 (that is 0.1 °C) |
| Minimum interval | 60 s |
| Maximum interval | 1800 s |

A battery thermometer sleeps: the setting must be sent right after one of its messages (wake it by warming it a
little in your hand, for example).

## Advice

- Place the thermometer away from the stove, from windows and from the sun.
- A room warms up slowly: keep a *delay between two changes* of at least 30 min.
