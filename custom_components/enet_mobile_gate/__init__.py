"""Home Assistant integration for Jung/Gira eNet Mobile Gate."""

import logging
from datetime import timedelta

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import GatewayClient, GatewayError, active_items
from .const import DOMAIN

PLATFORMS = [Platform.SWITCH, Platform.LIGHT, Platform.COVER, Platform.SCENE]


class GatewayCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client, project):
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=15),
        )
        self.client = client
        self.project = project
        self.items = active_items(project)

    async def _async_update_data(self):
        registry = er.async_get(self.hass)
        platforms = {"BINAER": "switch", "DIMMER": "light", "JALOUSIE": "cover"}
        channels = []
        for item in self.items:
            number = int(item["NUMBER"])
            entity_id = registry.async_get_entity_id(
                platforms[item["TYPE"].upper()],
                DOMAIN,
                f"{self.config_entry.unique_id}_{number}",
            )
            registered = registry.async_get(entity_id) if entity_id else None
            if registered is None or not registered.disabled:
                channels.append(number)
        if not channels:
            return {}
        try:
            return await self.client.states(channels)
        except GatewayError as err:
            raise UpdateFailed(str(err)) from err


async def async_setup_entry(hass, entry):
    from homeassistant.exceptions import ConfigEntryNotReady

    client = GatewayClient(entry.data[CONF_HOST], entry.data[CONF_PORT])
    try:
        project = await client.project()
    except GatewayError as err:
        raise ConfigEntryNotReady(str(err)) from err
    coordinator = GatewayCoordinator(hass, entry, client, project)
    await coordinator.async_config_entry_first_refresh()
    gateway_device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.unique_id)},
        name="eNet Mobile Gate",
        manufacturer="Jung / Gira",
        model="eNet Mobile Gate",
        sw_version=project.get("FIRMWARE"),
    )
    coordinator.gateway_device_id = gateway_device.id
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
