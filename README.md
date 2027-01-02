# eNet Mobile Gate for Home Assistant

[![Tests](https://github.com/mtoensing/ha-enet-mobile-gate/actions/workflows/tests.yml/badge.svg)](https://github.com/mtoensing/ha-enet-mobile-gate/actions/workflows/tests.yml)
[![Validate](https://github.com/mtoensing/ha-enet-mobile-gate/actions/workflows/validate.yml/badge.svg)](https://github.com/mtoensing/ha-enet-mobile-gate/actions/workflows/validate.yml)

![Integration icon](custom_components/enet_mobile_gate/brand/icon.png)

Control the older **Jung/Gira eNet Mobile Gate** locally from Home Assistant,
without ioBroker or a cloud service. Supports the gateway's TCP interface on
port 9050, protocol 0.03. **The newer eNet Smart Home Server is not supported.**

This is an independent community integration, not an official Jung/Gira or
Home Assistant Core integration. The protocol implementation was ported from
[stoffel7/ioBroker.enet](https://github.com/stoffel7/ioBroker.enet), adapter 2.0.10,
commit `118f8114b0caa084639c3b36f7c38989bbd82381`, under the MIT license.

## Requirements

- Home Assistant 2026.11.0 or newer.
- An already configured eNet Mobile Gate and paired actuators.
- Direct network access from Home Assistant to the gateway's TCP port 9050.
- No username or password is required by this gateway interface.

## Installation

### HACS

Until this repository is included in the default HACS catalog, add
`https://github.com/mtoensing/ha-enet-mobile-gate` as a **custom repository**,
category **Integration**. Download **eNet Mobile Gate**, restart Home Assistant,
then add it under **Settings → Devices & services → Add integration**.

[Open repository in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=mtoensing&repository=ha-enet-mobile-gate&category=integration)

### Manual installation

1. Download a release from [GitHub Releases](https://github.com/mtoensing/ha-enet-mobile-gate/releases).
2. Copy `custom_components/enet_mobile_gate` to the same location inside your
   Home Assistant configuration directory.
3. Restart Home Assistant.
4. Open **Settings → Devices & services → Add integration → eNet Mobile Gate**.

## Configuration

| Field | Meaning |
| --- | --- |
| Host / IP address | Network address of your Mobile Gate |
| TCP port | Defaults to `9050` |
| Invert cover position | Enabled by default: eNet 0% is interpreted as fully open |

Home Assistant uses 100% for fully open covers. Verify the direction during
an intentional, supervised first movement and change this setting if needed.

To change these settings later, open the integration entry's **⋮ → Reconfigure**
menu. The new connection and project ID are checked before saving. Changing
the address preserves existing entity IDs, device identifiers, names and
references in automations. Use reconfiguration instead of deleting the entry.

The project ID is local to the gateway, not a globally unique hardware ID.
Another gateway with the same project ID cannot be distinguished reliably.
Automatic identification after deleting and recreating the integration, or
adding the same gateway through a different hostname, is not guaranteed.

## Supported functions

| Gateway channel | Home Assistant entity | Functions |
| --- | --- | --- |
| Binaer | Switch | On/off and reported state |
| Dimmer | Light | On/off and brightness |
| Jalousie | Cover | Open, close, set position |
| Scene | Scene | Activate; disabled by default |

Channels of type `NONE` are ignored. Scenes are disabled by default because
the gateway also reports unused scene slots and global group functions.
Enable only the scenes you intend to use in the entity settings.

There are no integration-specific actions, triggers or conditions. Use the
standard Home Assistant switch, light, cover and scene actions and state-based
automations.

## Options

Under **Settings → Devices & services → eNet Mobile Gate → Configure**:

- **Import gateway scenes** (default: on). Switch off to skip the gateway scenes;
  scene entities and devices created earlier are removed.
- **Control mode** for every blind channel (see below).
- **Long press duration** (default 2 s) and **Return to 50 % after** (default 0.5 s;
  use 2.5 s with HomeKit or a Matter bridge, see below).

Changing an option reloads the integration.

## Blind control modes

The project list does not reveal which technology a blind channel uses, so each
blind channel can be set to one of three modes:

| Mode | For | Behavior |
|---|---|---|
| **eNet** (default) | eNet actuators with feedback | Position control and state polling, as before. |
| **Short moves via separate buttons** | Push-button actuators, e.g. older Gira Funkbus actuators via the radio bus converter | Open/close by long press, stop by short press, extra **Step up** / **Step down** buttons. Assumed open/closed state (like MQTT `optimistic: true`), restored after a restart. |
| **Short moves via small position changes** | Push-button actuators | The cover rests at 50 %. A target above 75 % opens fully, 51–75 % steps up, 25–49 % steps down, below 25 % closes fully. Afterwards the cover returns to 50 %. No extra buttons. |

Right after the first setup all blind channels use the eNet mode. Push-button
actuators then show up as unavailable, and the log lists them as channels without
a state; set their control mode in the options. Push-button actuators never
report a state, so they are not polled. The commands
match the eNet app: a long press is `STATE` ON/OFF with `LONG_CLICK` ON, released
with `LONG_CLICK` OFF after the configured duration; a short press is `STATE`
ON/OFF without `LONG_CLICK` (`ON` = up). Any short press stops a moving blind.

> [!TIP]
> **Using HomeKit or a Matter bridge?** With the mode *Short moves via small
> position changes*, set **Return to 50 % after** to **2.5 s**. HomeKit and Matter
> controllers (Apple Home, Alexa, Google Home) report changes in intervals and
> briefly keep showing the target they sent. With the default 0.5 s the cover is
> back at 50 % before they notice the change, so they keep showing the old target
> or miss the return to 50 %. Home Assistant itself shows the state correctly with
> any value.

## Disable individual devices

Each channel has its own device, connected to the Mobile Gate gateway device.
Open **Settings → Devices & services → Devices**, select the socket or other
channel, open its device settings and turn off **Enable device**. To disable
only an entity, use its entity settings instead.

Disabled channels are excluded from the next scheduled status request.
If all channels are disabled, no channel status request is sent. Disabling a
socket in Home Assistant does **not** physically turn it off. Enable it again
through the same settings; Home Assistant may reload the integration after a
short delay.

When upgrading from 0.1.0, existing entities move to their channel devices
without changing their entity IDs. Areas and labels assigned to the old
shared gateway device are not automatically copied to channel devices.
Previously disabled entities may only receive their new device association
when enabled again.

## Updates and failures

Enabled channel states are collected every 15 seconds using a short-lived TCP
connection, following the original adapter. State updates can therefore lag
behind a wall switch or movement. Gateway configuration changes are picked up
when the integration is reloaded.

If only some channel states arrive before a timeout or connection close, those
states remain usable and missing channels become unavailable. A failed request
with no states makes the polled entities unavailable. The next scheduled poll
tries again. Unknown values (`-1`, `UNDEFINED`) remain unknown.

Control commands are **never retried automatically**. An acknowledgement means
that a command was accepted, not that physical movement has completed.

## Limitations and testing

- Tested with Mobile Gate firmware 0.91. Other firmware needs independent testing.
- Protocol and entity tests use a simulated local TCP gateway and do not operate
  real devices. See [the test suite](tests) for the covered cases.
- A supervised cover movement was confirmed on one installation. Physical
  switching, dimming and scene activation still need wider device testing.
- No stop command or slat-angle control: the examined protocol implementation
  does not establish a reliable command for these functions.
- No automatic discovery, actuator pairing or migration of ioBroker automations.
- Continuous operation alongside ioBroker has not been validated.

## Troubleshooting

- **Cannot connect:** check the gateway address and ensure TCP port 9050 is
  reachable from Home Assistant. This integration is not for the Smart Home Server.
- **A channel is unavailable:** check whether it reports a state at the gateway;
  the integration retries on the next poll. Reload after changing gateway channels.
- **A socket is still visible:** hiding and disabling are different settings;
  disable the device or entity to stop its polling.
- **Wrong cover direction:** change the inversion setting through Reconfigure.
- **Different project:** reconfiguration refuses an address reporting a different
  project. Confirm that you selected the original gateway and project.

For problems, open a [GitHub issue](https://github.com/mtoensing/ha-enet-mobile-gate/issues)
with Home Assistant version, gateway firmware, channel type and relevant error
messages. Remove personal names, addresses and credentials from logs.

## Removal

Remove the integration entry under **Settings → Devices & services**. If using
HACS, remove its download there as well; for manual installations remove the
`custom_components/enet_mobile_gate` directory. Restart Home Assistant after
removing the integration files. Physical gateway configuration is unaffected.

## Development

```sh
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/ruff check custom_components tests
.venv/bin/ruff format --check custom_components tests
```

The public CI also runs HACS validation and Home Assistant hassfest.
See [CHANGELOG.md](CHANGELOG.md) for releases and [CONTRIBUTING.md](CONTRIBUTING.md)
for contributions and the HACS submission checklist.

## License

[MIT](LICENSE). Original adapter copyright notices are retained. The app icon is the Gira eNet artwork supplied by the repository owner;
its artwork is excluded from the MIT code license. See the
[icon attribution](ICON-NOTICE.md).
