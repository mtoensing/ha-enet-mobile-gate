"""Constants for eNet Mobile Gate."""

DOMAIN = "enet_mobile_gate"

# Options: control mode per blind channel.
#   enet      - eNet actuator with position feedback (default)
#   buttons   - push-button actuator (e.g. Gira Funkbus behind the radio bus
#               converter), short moves via separate step up/down buttons
#   position  - push-button actuator, short moves via small position changes;
#               the cover rests at 50 %
# Push-button actuators never report a state, so they are not polled.
CONF_CHANNEL_MODES = "channel_modes"
MODE_ENET = "enet"
MODE_BUTTONS = "buttons"
MODE_POSITION = "position"
CHANNEL_MODES = [MODE_ENET, MODE_BUTTONS, MODE_POSITION]

# Older option (0.2.0-funkbus1..5): list of push-button channels, read as "buttons".
CONF_PUSHBUTTON_CHANNELS = "pushbutton_channels"

CONF_RELEASE_DELAY = "release_delay"
DEFAULT_RELEASE_DELAY = 2.0
CONF_RESET_DELAY = "reset_delay"
DEFAULT_RESET_DELAY = 0.5

# Option: create scene entities for the gateway scenes (default: yes).
CONF_IMPORT_SCENES = "import_scenes"


def _options(entry) -> dict:
    return getattr(entry, "options", None) or {}


def channel_modes(entry) -> dict[int, str]:
    options = _options(entry)
    modes = {int(n): MODE_BUTTONS for n in options.get(CONF_PUSHBUTTON_CHANNELS, [])}
    modes.update({int(n): mode for n, mode in options.get(CONF_CHANNEL_MODES, {}).items()})
    return modes


def channel_mode(entry, number: int) -> str:
    return channel_modes(entry).get(int(number), MODE_ENET)


def pushbutton_channels(entry) -> set[int]:
    """Channels without state feedback (both push-button modes)."""
    return {n for n, mode in channel_modes(entry).items() if mode != MODE_ENET}


def release_delay(entry) -> float:
    return float(_options(entry).get(CONF_RELEASE_DELAY, DEFAULT_RELEASE_DELAY))


def reset_delay(entry) -> float:
    return float(_options(entry).get(CONF_RESET_DELAY, DEFAULT_RESET_DELAY))


def import_scenes(entry) -> bool:
    return bool(_options(entry).get(CONF_IMPORT_SCENES, True))
