"""Home Assistant integration for Jung/Gira eNet Mobile Gate."""

import logging
from datetime import timedelta

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import GatewayClient, GatewayError, active_items
from .const import DOMAIN, pushbutton_channels, release_delay
from .pushbutton import PushButtonController

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SWITCH, Platform.LIGHT, Platform.COVER, Platform.SCENE, Platform.BUTTON]


class GatewayCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client, project, used=None):
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=15),
        )
        self.client = client
        self.project = project
        self.items = active_items(project, used)
        self._silent_logged = []

    async def _async_update_data(self):
        registry = er.async_get(self.hass)
        platforms = {"BINAER": "switch", "DIMMER": "light", "JALOUSIE": "cover"}
        pushbuttons = pushbutton_channels(self.config_entry)
        channels = []
        for item in self.items:
            number = int(item["NUMBER"])
            if number in pushbuttons:
                continue  # push-button actuators never report a state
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
            data = await self.client.states(channels)
        except GatewayError as err:
            raise UpdateFailed(str(err)) from err
        silent = sorted(set(channels) - set(data))
        if silent and silent != self._silent_logged:
            _LOGGER.info(
                "No state from channels %s. If these are push-button actuators "
                "(e.g. Gira Funkbus), change their control mode in the integration options",
                silent,
            )
        self._silent_logged = silent
        return data


async def async_setup_entry(hass, entry):
    from homeassistant.exceptions import ConfigEntryNotReady

    client = GatewayClient(entry.data[CONF_HOST], entry.data[CONF_PORT])
    try:
        project = await client.project()
    except GatewayError as err:
        raise ConfigEntryNotReady(str(err)) from err
    try:
        used = await client.used_channels()
    except GatewayError as err:
        # Older firmware may not answer; fall back to all typed channels.
        _LOGGER.warning("Could not read occupied channels, using project list: %s", err)
        used = None
    else:
        skipped = sorted(
            int(i["NUMBER"]) for i in active_items(project) if int(i["NUMBER"]) not in used
        )
        if skipped:
            _LOGGER.info("Ignoring channels not occupied on the gateway: %s", skipped)
    coordinator = GatewayCoordinator(hass, entry, client, project, used)
    coordinator.pushbutton = PushButtonController(client, release_delay(entry))
    entry.async_on_unload(coordinator.pushbutton.cancel_all)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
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


async def _async_options_updated(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
