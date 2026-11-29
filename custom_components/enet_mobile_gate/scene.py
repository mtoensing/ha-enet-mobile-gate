"""Gateway scenes. Exposed disabled by default, including empty scene slots."""

from homeassistant.components.scene import Scene

from .entity import GatewayEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(
        GatewayScene(c, i) for i in c.project["ITEMS"] if i.get("TYPE", "").upper() == "SCENE"
    )


class GatewayScene(GatewayEntity, Scene):
    _attr_entity_registry_enabled_default = False

    async def async_activate(self, **kwargs):
        await self.send("ON")
