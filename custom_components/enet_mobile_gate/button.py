"""Step buttons (short press up/down) for blind channels in "buttons" mode."""

from homeassistant.components.button import ButtonEntity
from homeassistant.helpers import entity_registry as er

from .const import MODE_BUTTONS, channel_mode
from .entity import GatewayEntity

STEPS = {
    "step_up": (True, "mdi:archive-arrow-up-outline"),
    "step_down": (False, "mdi:archive-arrow-down-outline"),
}


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    entities = [
        GatewayStepButton(c, item, key)
        for item in c.items
        if item["TYPE"].upper() == "JALOUSIE"
        and channel_mode(entry, int(item["NUMBER"])) == MODE_BUTTONS
        for key in STEPS
    ]
    # Drop step buttons of channels that no longer use the "buttons" mode.
    wanted = {e.unique_id for e in entities}
    registry = er.async_get(hass)
    for registered in er.async_entries_for_config_entry(registry, entry.entry_id):
        if registered.domain == "button" and registered.unique_id not in wanted:
            registry.async_remove(registered.entity_id)
    async_add_entities(entities)


class GatewayStepButton(GatewayEntity, ButtonEntity):
    def __init__(self, coordinator, item, key):
        super().__init__(coordinator, item)
        del self._attr_name  # use the translated name ("Step up"/"Step down")
        self._up, self._attr_icon = STEPS[key]
        self._attr_unique_id = f"{self._attr_unique_id}_{key}"
        self._attr_translation_key = key

    async def async_press(self):
        await self.pushbutton_call("short_press", self._up)
