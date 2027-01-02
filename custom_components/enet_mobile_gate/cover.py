"""eNet blinds, mapped from closed percentage to HA open percentage.

Each blind channel has a control mode (integration options):

- enet: eNet actuator with position feedback, controlled by position.
- buttons: push-button actuator (e.g. Gira Funkbus) without feedback. Open/close
  by long press, stop by short press; short moves via separate step buttons.
  The open/closed state is assumed from the last command and restored after a
  restart.
- position: push-button actuator without feedback, short moves via the position
  slider. The cover rests at 50 %; a target above 75 % opens fully, 51–75 % steps
  up, 25–49 % steps down and below 25 % closes fully. After each command the
  cover returns to 50 % after a short delay.
"""

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.const import STATE_CLOSED, STATE_OPEN
from homeassistant.core import callback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.restore_state import RestoreEntity

from .client import level
from .const import MODE_BUTTONS, MODE_POSITION, reset_delay
from .entity import GatewayEntity

REST_POSITION = 50


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(GatewayCover(c, i) for i in c.items if i["TYPE"].upper() == "JALOUSIE")


def position_action(position: int) -> tuple[str, bool] | None:
    """Map a target position (HA: 100 = open) to a push-button command."""
    if position > 75:
        return "long_press", True
    if position > REST_POSITION:
        return "short_press", True
    if position >= 25 and position < REST_POSITION:
        return "short_press", False
    if position < 25:
        return "long_press", False
    return None  # exactly the rest position: nothing to do


class GatewayCover(GatewayEntity, RestoreEntity, CoverEntity):
    _attr_device_class = CoverDeviceClass.SHUTTER
    _shown_position = None
    _reset_handle = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if self.mode != MODE_BUTTONS:
            return
        controller = self.coordinator.pushbutton
        last = await self.async_get_last_state()
        if last is not None and last.state in {STATE_OPEN, STATE_CLOSED}:
            controller.restore(self.number, last.state == STATE_CLOSED)
        self.async_on_remove(controller.add_listener(self.number, self.async_write_ha_state))

    async def async_will_remove_from_hass(self):
        self._cancel_reset()
        await super().async_will_remove_from_hass()

    @property
    def supported_features(self):
        features = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE
        if self.mode == MODE_BUTTONS:
            return features | CoverEntityFeature.STOP
        if self.mode == MODE_POSITION:
            return features | CoverEntityFeature.STOP | CoverEntityFeature.SET_POSITION
        return features | CoverEntityFeature.SET_POSITION

    @property
    def assumed_state(self):
        return self.is_pushbutton

    @property
    def invert_position(self):
        return self.coordinator.config_entry.data.get("invert_cover_position", True)

    @property
    def current_cover_position(self):
        if self.mode == MODE_POSITION:
            return REST_POSITION if self._shown_position is None else self._shown_position
        if self.is_pushbutton:
            return None
        value = level(self.state_data)
        if value is None:
            return None
        return 100 - value if self.invert_position else value

    @property
    def is_closed(self):
        if self.mode == MODE_BUTTONS:
            return self.coordinator.pushbutton.is_closed(self.number)
        pos = self.current_cover_position
        return pos == 0 if pos is not None else None

    async def async_open_cover(self, **kwargs):
        if self.is_pushbutton:
            await self.pushbutton_call("long_press", True)
            self._show_briefly(100)
            return
        await self.async_set_cover_position(**{ATTR_POSITION: 100})

    async def async_close_cover(self, **kwargs):
        if self.is_pushbutton:
            await self.pushbutton_call("long_press", False)
            self._show_briefly(0)
            return
        await self.async_set_cover_position(**{ATTR_POSITION: 0})

    async def async_stop_cover(self, **kwargs):
        if self.is_pushbutton:
            await self.pushbutton_call("stop")

    async def async_set_cover_position(self, **kwargs):
        position = kwargs[ATTR_POSITION]
        if self.mode == MODE_POSITION:
            action = position_action(position)
            if action is not None:
                await self.pushbutton_call(*action)
            self._show_briefly(position)
            return
        await self.send("VALUE_BLINDS", 100 - position if self.invert_position else position)

    # -- position mode: show the target briefly, then return to the rest position

    def _show_briefly(self, position):
        if self.mode != MODE_POSITION:
            return
        self._cancel_reset()
        self._shown_position = position
        self.async_write_ha_state()
        self._reset_handle = async_call_later(
            self.hass, reset_delay(self.coordinator.config_entry), self._reset_position
        )

    @callback
    def _reset_position(self, _now=None):
        self._reset_handle = None
        self._shown_position = None
        self.async_write_ha_state()

    def _cancel_reset(self):
        if self._reset_handle is not None:
            self._reset_handle()
            self._reset_handle = None
