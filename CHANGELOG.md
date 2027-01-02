# Changelog

## 0.1.3-fix2

- Setup no longer fails with "No channel states received" when the gateway
  confirms the sign-in but some or all channels never report a state. Such
  channels stay unavailable and are logged. Setup still fails if the gateway does
  not answer at all.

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
