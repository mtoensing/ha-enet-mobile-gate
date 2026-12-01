# Changelog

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
