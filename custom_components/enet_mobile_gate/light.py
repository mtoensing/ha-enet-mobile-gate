"""eNet dimmers."""

from typing import ClassVar

from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity

from .client import level
from .entity import GatewayEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(GatewayLight(c, i) for i in c.items if i["TYPE"].upper() == "DIMMER")


class GatewayLight(GatewayEntity, LightEntity):
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes: ClassVar[set[ColorMode]] = {ColorMode.BRIGHTNESS}

    @property
    def is_on(self):
        state = self.state_data.get("STATE")
        if state in {"ON", "OFF"}:
            return state == "ON"
        value = level(self.state_data)
        return value > 0 if value is not None else None

    @property
    def brightness(self):
        value = level(self.state_data)
        return round(value * 255 / 100) if value is not None else None

    async def async_turn_on(self, **kwargs):
        if ATTR_BRIGHTNESS in kwargs:
            await self.send("VALUE_DIMM", round(kwargs[ATTR_BRIGHTNESS] * 100 / 255))
        else:
            await self.send("ON")

    async def async_turn_off(self, **kwargs):
        await self.send("OFF")
