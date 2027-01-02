"""Common channel entity implementation."""

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import GatewayError
from .const import DOMAIN, MODE_ENET, channel_mode


class GatewayEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, item):
        super().__init__(coordinator)
        self.item = item
        self.number = int(item["NUMBER"])
        gateway_id = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{gateway_id}_{self.number}"
        self._attr_name = None
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{gateway_id}_{self.number}")},
            name=item["NAME"],
            manufacturer="Jung / Gira",
            model=f"eNet {item.get('TYPE', 'channel')}",
            via_device_id=coordinator.gateway_device_id,
        )

    @property
    def mode(self):
        return channel_mode(self.coordinator.config_entry, self.number)

    @property
    def is_pushbutton(self):
        return self.mode != MODE_ENET

    @property
    def available(self):
        if self.is_pushbutton:
            return True  # no state feedback; commands report their own errors
        return super().available and (
            self.item.get("TYPE", "").upper() == "SCENE"
            or self.number in (self.coordinator.data or {})
        )

    @property
    def state_data(self):
        return (self.coordinator.data or {}).get(self.number, {})

    async def pushbutton_call(self, method, *args):
        try:
            await getattr(self.coordinator.pushbutton, method)(self.number, *args)
        except GatewayError as err:
            raise HomeAssistantError(str(err)) from err

    async def send(self, state, value=None):
        try:
            await self.coordinator.client.set_value(self.number, state, value)
        except GatewayError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
