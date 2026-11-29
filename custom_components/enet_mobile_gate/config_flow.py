"""Configure eNet Mobile Gate through the UI."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT

from .client import PORT, GatewayClient, GatewayError
from .const import DOMAIN


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            user_input[CONF_HOST] = user_input[CONF_HOST].strip()
            try:
                project = await GatewayClient(
                    user_input[CONF_HOST], user_input[CONF_PORT]
                ).project()
            except GatewayError:
                errors["base"] = "cannot_connect"
            else:
                # Project IDs are local, so include host to avoid cross-gateway collisions.
                await self.async_set_unique_id(f"{user_input[CONF_HOST]}:{project['PROJECT_ID']}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="eNet Mobile Gate", data=user_input)
        return self.async_show_form(
            step_id="user",
            errors=errors,
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST): vol.All(str, vol.Length(min=1)),
                    vol.Optional("invert_cover_position", default=True): bool,
                    vol.Required(CONF_PORT, default=PORT): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=65535)
                    ),
                }
            ),
        )
