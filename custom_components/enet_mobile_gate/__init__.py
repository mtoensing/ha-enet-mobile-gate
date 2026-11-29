"""Home Assistant integration for Jung/Gira eNet Mobile Gate."""

import logging
from datetime import timedelta

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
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
        try:
            return await self.client.states([int(i["NUMBER"]) for i in self.items])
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
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
