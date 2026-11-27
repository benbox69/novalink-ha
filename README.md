# NovaLink integration

Home Assistant integration that drives a **Micronova** pellet stove through the entities of the NovaLink board, or of
any similar ESPHome interface. It replaces the internal thermostat of the stove.

📖 **Full documentation in the wiki:** [English](https://github.com/benbox69/novalink-ha/wiki) ·
[Français](https://github.com/benbox69/novalink-ha/wiki/Accueil)

## Features

- [Presets](https://github.com/benbox69/novalink-ha/wiki/Presets): Comfort, Eco, Auto (day / night), Away
  (automatic with presence), Boost, Manual, and a quiet night.
- [Adaptive power](https://github.com/benbox69/novalink-ha/wiki/Adaptive-power) and
  [pre-heat](https://github.com/benbox69/novalink-ha/wiki/Pre-heat), learnt from your house.
- [Room sensor](https://github.com/benbox69/novalink-ha/wiki/Room-sensor): regulate on the room rather than on the
  stove probe.
- [Stove protection](https://github.com/benbox69/novalink-ha/wiki/Safety): no stop during the ignition, minimum off
  time, maximum temperature, EEPROM write budget.
- [Alerts, open windows, pellet level, maintenance](https://github.com/benbox69/novalink-ha/wiki/Alerts-windows-pellets-maintenance).
- [TERM contact](https://github.com/benbox69/novalink-ha/wiki/TERM-contact) (optional).

## Requirements

A Micronova pellet stove with an on/off switch, a room temperature, the stove state (text or Micronova code 0–10) and
the stove setpoint in Home Assistant. Developed on a Micronova X100 EVO board. See
[NovaLink board](https://github.com/benbox69/novalink-ha/wiki/NovaLink-board).

## Installation

[![Open in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=benbox69&repository=novalink-ha&category=integration)

The button opens NovaLink in the Marketplace of your Home Assistant (2026.11 or later; on older
versions, use HACS with the same steps): add the repository, download **NovaLink**, restart Home Assistant, then add the integration:

[![Add the NovaLink integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=novalink)

Without the button: in the Marketplace (HACS before 2026.11), add the custom repository
`https://github.com/benbox69/novalink-ha` as an *Integration*, download **NovaLink**, then restart Home Assistant.

By hand: copy `custom_components/novalink/` into `/config/custom_components/`, then restart Home Assistant.

Then *Settings → Devices & services → Add integration → NovaLink*. The first mode applies at once: it may light or
stop the stove. [First setup, uninstall](https://github.com/benbox69/novalink-ha/wiki/Install) ·
[all settings](https://github.com/benbox69/novalink-ha/wiki/Settings).

## Known limitations

- TERM regulation has not been tried on a real X100 EVO yet.
- The pellet level assumes a hopper of constant section.
- A stove cannot be driven by two entries.

## Help

[Troubleshooting](https://github.com/benbox69/novalink-ha/wiki/Troubleshooting). Diagnostics can be downloaded from
the integration page (entities that name people are redacted).
