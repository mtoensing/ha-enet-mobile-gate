# Contributing

Keep changes specific to the older eNet Mobile Gate. Preserve entity and device
registry identifiers across updates. Do not retry commands that can cause a
physical action. Use native Home Assistant devices, entities and config flows.

## Checks

Install `requirements-dev.txt` with Python 3.14 and run the commands in README.
Tests must use mocks or a local simulated TCP gateway, never a real actuator.
The GitHub workflows run tests, Ruff, hassfest and HACS validation.

Report separately whether a feature was tested with real hardware. Include the
firmware and channel type; do not include private installation exports or tokens.

## Release and HACS submission

1. Update `manifest.json` and `CHANGELOG.md` together.
2. Push the changes and ensure **Tests**, **Hassfest** and **HACS** are green.
   HACS validation must pass without ignored checks.
3. Publish a GitHub release for that exact checked commit, using a version tag
   matching the manifest (for example `v0.1.1`). A tag alone is insufficient.
4. As repository owner or major contributor, fork
   [hacs/default](https://github.com/hacs/default), create a branch from `master`
   and add `mtoensing/ha-enet-mobile-gate` to `integration` in alphabetical order.
5. Open an editable pull request following that repository's current template.

Suggested submission description:

> Add eNet Mobile Gate, a local TCP integration for the older Jung/Gira Mobile
> Gate (not the eNet Smart Home Server). Supports switches, dimmers, covers and
> gateway scenes, UI setup/reconfiguration and per-channel device disabling.
> HACS and hassfest validation pass without ignored checks. The repository has
> an MIT license, local brand assets and a published release.

Use that description only after the referenced checks and release exist.
Official instructions: https://www.hacs.xyz/docs/publish/include/.

## Home Assistant Core

This repository is a custom integration and does not claim a Bronze quality tier.
Before a Core contribution, clarify eligibility of the older gateway with the
Home Assistant maintainers, extract the protocol into a separately published
Python/PyPI library, meet every applicable Bronze rule, add official integration
documentation and submit a minimal first platform. HACS readiness is separate
from acceptance into Core.
