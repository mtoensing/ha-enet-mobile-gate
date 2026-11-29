"""eNet blinds, mapped from closed percentage to HA open percentage."""

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)

from .client import level
from .entity import GatewayEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(GatewayCover(c, i) for i in c.items if i["TYPE"].upper() == "JALOUSIE")


class GatewayCover(GatewayEntity, CoverEntity):
    _attr_device_class = CoverDeviceClass.SHUTTER
    _attr_supported_features = (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.SET_POSITION
    )

    @property
    def invert_position(self):
        return self.coordinator.config_entry.data.get("invert_cover_position", True)

    @property
    def current_cover_position(self):
        value = level(self.state_data)
        if value is None:
            return None
        return 100 - value if self.invert_position else value

    @property
    def is_closed(self):
        pos = self.current_cover_position
        return pos == 0 if pos is not None else None

    async def async_open_cover(self, **kwargs):
        await self.async_set_cover_position(**{ATTR_POSITION: 100})

    async def async_close_cover(self, **kwargs):
        await self.async_set_cover_position(**{ATTR_POSITION: 0})

    async def async_set_cover_position(self, **kwargs):
        position = kwargs[ATTR_POSITION]
        await self.send("VALUE_BLINDS", 100 - position if self.invert_position else position)
