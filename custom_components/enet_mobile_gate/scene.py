"""Gateway scenes. Exposed disabled by default, including empty scene slots.

Scenes can be switched off completely in the integration options.
"""

from homeassistant.components.scene import Scene
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, import_scenes
from .entity import GatewayEntity


def _scene_items(project):
    return [i for i in project["ITEMS"] if i.get("TYPE", "").upper() == "SCENE"]


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    if not import_scenes(entry):
        _remove_scenes(hass, entry, _scene_items(c.project))
        return
    async_add_entities(GatewayScene(c, i) for i in _scene_items(c.project))


def _remove_scenes(hass, entry, items):
    """Remove scene entities and their per-scene devices created earlier."""
    entities = er.async_get(hass)
    for registered in er.async_entries_for_config_entry(entities, entry.entry_id):
        if registered.domain == "scene":
            entities.async_remove(registered.entity_id)
    devices = dr.async_get(hass)
    for item in items:
        device = devices.async_get_device_by_identifier(
            (DOMAIN, f"{entry.unique_id}_{int(item['NUMBER'])}"), entry.entry_id
        )
        # Keep the device if anything else still belongs to it.
        if device is not None and not er.async_entries_for_device(
            entities, device.id, include_disabled_entities=True
        ):
            devices.async_remove_device(device.id)


class GatewayScene(GatewayEntity, Scene):
    _attr_entity_registry_enabled_default = False

    async def async_activate(self, **kwargs):
        await self.send("ON")
