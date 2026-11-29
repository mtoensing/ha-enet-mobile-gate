"""eNet binary actuators."""

from homeassistant.components.switch import SwitchEntity

from .entity import GatewayEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(GatewaySwitch(c, i) for i in c.items if i["TYPE"].upper() == "BINAER")


class GatewaySwitch(GatewayEntity, SwitchEntity):
    @property
    def is_on(self):
        state = self.state_data.get("STATE")
        return {"ON": True, "OFF": False}.get(state)

    async def async_turn_on(self, **kwargs):
        await self.send("ON")

    async def async_turn_off(self, **kwargs):
        await self.send("OFF")
