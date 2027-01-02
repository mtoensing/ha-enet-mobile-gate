# Changelog

## 0.3.0-funkbus2

- Setup no longer fails with "No channel states received" when the gateway
  confirms the sign-in but no channel reports a state (e.g. an installation with
  only push-button actuators that are not yet configured as such). Silent
  channels stay unavailable and are logged with a hint to the control mode option.
  Setup still fails if the gateway does not answer at all.

## 0.3.0-funkbus1

- Control mode per blind channel in the options: eNet, short moves via separate
  buttons, or short moves via small position changes (cover rests at 50 %;
  >75 % opens, 51–75 % steps up, 25–49 % steps down, <25 % closes).
- New option "Return to 50 % after" (default 0.5 s).
- Existing push-button channels are taken over as "separate buttons".

## 0.2.0-funkbus5

- Use the device registry API of Home Assistant 2026.11
  (`async_get_device_by_identifier`, `async_remove_device`) when removing scene
  devices; the previous calls are deprecated and stop working in 2027.8.

## 0.2.0-funkbus4

- Switching off "Import gateway scenes" now also removes the per-scene devices,
  not only the scene entities.

## 0.2.0-funkbus3

- New option "Import gateway scenes" (default on). When switched off, no scene
  entities are created and existing ones are removed.

## 0.2.0-funkbus2

- Push-button covers keep an assumed open/closed state from the last command
  (like MQTT `optimistic: true`) and restore it after a restart.

## 0.2.0-funkbus1

- New option to mark blind channels as push-button actuators (e.g. Gira Funkbus
  behind the radio bus converter). Such covers open/close by long press, stop by
  short press, get step up/down buttons and are not polled for a state.
- Configurable long press duration (default 2 s).

## 0.1.3-fix1

- Sign in only to channels the gateway reports as occupied
  (`GET_CHANNEL_INFO_ALL_REQ`). Unpaired leftovers and internal channels in the
  project list (e.g. "MasterDimmen") made the gateway reject the whole sign-in
  with `INDICATION` / `STATE -12`, so setup failed with "No channel states received".
- Report a rejected sign-in as such instead of waiting for the timeout.
- Fall back to the previous behavior if the gateway does not answer the channel query.

## 0.1.3

- Use the owner-supplied Gira eNet artwork without the previously added frame.
- No control, polling or configuration behavior changes.

## 0.1.2

- Replace the Smart Home app icon with the Gira eNet icon supplied by the owner.
- No control, polling or configuration behavior changes.

## 0.1.1

- Give each gateway channel its own Home Assistant device, linked to the gateway.
- Respect disabled entities and devices when polling channel states.
- Add UI reconfiguration for host/IP address, TCP port and cover direction.
- Preserve existing entity and device identifiers when changing the gateway address.
- Validate the reported project before saving a new address.
- Keep received channel states when another channel fails to respond; mark only
  missing channels unavailable. Retry state reads on the next scheduled update.
- Validate project channels and malformed command acknowledgements.
- Add integration icons and HACS/hassfest validation workflows.

## 0.1.0

- Initial custom integration for the older Jung/Gira eNet Mobile Gate.
- Local TCP support for switches, dimmers, covers and gateway scenes.
