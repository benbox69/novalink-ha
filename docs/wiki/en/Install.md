# Installation

## What you need

**Required** – four entities of the stove in Home Assistant:

| Role | Example with the NovaLink board |
|---|---|
| On/off switch | `Stove` |
| Temperature to regulate on | `Room temperature` (probe of the stove) or a thermometer of the room |
| Stove state (text or Micronova code) | `Stove state (code)` |
| Stove setpoint (number) | `Thermostat setpoint` |

**Recommended**:

- the **power level** (number 1–5): without it, no adaptive power and no quiet night;
- a **thermometer in the room**, away from the stove: see [Room sensor](Room-sensor);
- an **outdoor temperature** (weather station, weather integration…): NovaLink then learns how the house loses heat;
- the **smoke temperature**: NovaLink spots a weakening fire;
- the **NovaLink heartbeat** of the board: if Home Assistant stops answering, the board lowers the stove setpoint and
  lets the stove regulate.

## Install

**With the Marketplace, in one click** (Home Assistant 2026.11 or later; before, same steps with HACS):

[![Open in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=benbox69&repository=novalink-ha&category=integration)

The button opens NovaLink in the Marketplace of your Home Assistant. Add the repository, download **NovaLink** and restart Home
Assistant. Then add the integration:

[![Add the NovaLink integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=novalink)

**With the Marketplace, without the button** (HACS before 2026.11):

1. Add the custom repository `https://github.com/benbox69/novalink-ha` as an *Integration*.
2. Install **NovaLink**.
3. Restart Home Assistant.

**By hand**:

1. Copy the folder `custom_components/novalink/` into `/config/custom_components/`.
2. Restart Home Assistant.

Then: *Settings → Devices & services → Add integration → NovaLink*.

## First setup (two screens)

1. **Stove entities.** With a NovaLink board, the four entities are already filled in. You can also give the stove a
   name (name of the device and of its entities).
   For another setup, see [Without a NovaLink board](Without-NovaLink-board).
2. **First mode, targets and hours.** The first mode applies **as soon as you confirm**: NovaLink may light or stop
   the stove at once. With *Off*, NovaLink never lights the stove, but it **stops** it if it is in work or standby.

Everything else has a default, to adjust later in *Configure* (see [Settings](Settings)).

## Several stoves

Add NovaLink once per stove: each has its own name, settings and memory. A stove cannot be driven twice (NovaLink
refuses an entity already in use).

## Change an entity later

- *Configure* → **Stove entities** section: NovaLink reloads, without restarting Home Assistant.
- Or *Reconfigure* for the four required entities.

Changing the room thermometer keeps what was learnt (see [Room sensor](Room-sensor)).

## Uninstall

1. *Settings → Devices & services → NovaLink → ⋮ → Delete*. NovaLink stops driving the stove and forgets what it
   learnt.
2. Remove the files: *Marketplace → NovaLink → Remove*, or delete the folder `custom_components/novalink/`.
3. Restart Home Assistant.

NovaLink changes nothing as it leaves: the stove stays in its state, with the same setpoint and power, and the TERM
contact stays as it is. Check them and set the values you want.

With the NovaLink board: also turn *Protection without NovaLink* off on the board. Otherwise the protection, if armed
(the board has received a heartbeat), keeps acting: stove setpoint lowered to 22 °C (if it is higher) and TERM
contact opened. See [Safety](Safety).
