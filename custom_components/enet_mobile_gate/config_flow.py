"""Configure eNet Mobile Gate through the UI."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .client import PORT, GatewayClient, GatewayError
from .const import (
    CHANNEL_MODES,
    CONF_CHANNEL_MODES,
    CONF_IMPORT_SCENES,
    CONF_RELEASE_DELAY,
    CONF_RESET_DELAY,
    DOMAIN,
    channel_mode,
    import_scenes,
    release_delay,
    reset_delay,
)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow()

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
                for existing in self._async_current_entries():
                    if (
                        existing.data.get(CONF_HOST) == user_input[CONF_HOST]
                        and existing.data.get(CONF_PORT) == user_input[CONF_PORT]
                    ):
                        return self.async_abort(reason="already_configured")
                user_input["project_id"] = str(project["PROJECT_ID"])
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

    async def async_step_reconfigure(self, user_input=None):
        """Change the address without changing registry identities."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            user_input = dict(user_input)
            user_input[CONF_HOST] = user_input[CONF_HOST].strip()
            try:
                project = await GatewayClient(
                    user_input[CONF_HOST], user_input[CONF_PORT]
                ).project()
            except GatewayError:
                errors["base"] = "cannot_connect"
            else:
                expected = entry.data.get("project_id")
                if expected is None and entry.unique_id:
                    expected = entry.unique_id.rsplit(":", 1)[-1]
                if expected is None or str(project["PROJECT_ID"]) != str(expected):
                    errors["base"] = "wrong_project"
                elif any(
                    other.entry_id != entry.entry_id
                    and other.data.get(CONF_HOST) == user_input[CONF_HOST]
                    and other.data.get(CONF_PORT) == user_input[CONF_PORT]
                    for other in self._async_current_entries()
                ):
                    errors["base"] = "already_configured"
                else:
                    # The legacy ID includes the original address. Keep it permanently:
                    # all existing entity and device registry IDs are derived from it.
                    user_input["project_id"] = str(project["PROJECT_ID"])
                    return self.async_update_reload_and_abort(entry, data_updates=user_input)
        defaults = user_input or entry.data
        return self.async_show_form(
            step_id="reconfigure",
            errors=errors,
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST, default=defaults[CONF_HOST]): vol.All(
                        str, vol.Length(min=1)
                    ),
                    vol.Required(CONF_PORT, default=defaults[CONF_PORT]): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=65535)
                    ),
                    vol.Required(
                        "invert_cover_position",
                        default=defaults.get("invert_cover_position", True),
                    ): bool,
                }
            ),
        )


def _channel_field(item) -> str:
    """Form field per blind channel, readable without a translation."""
    return f"{int(item['NUMBER'])} – {item['NAME']}"


def _seconds(maximum):
    return NumberSelector(
        NumberSelectorConfig(
            min=0, max=maximum, step=0.1, unit_of_measurement="s", mode=NumberSelectorMode.BOX
        )
    )


class OptionsFlow(config_entries.OptionsFlow):
    """Integration options: scenes and the control mode of each blind channel."""

    async def async_step_init(self, user_input=None):
        coordinator = getattr(self.config_entry, "runtime_data", None)
        if coordinator is None:
            return self.async_abort(reason="not_loaded")
        blinds = [i for i in coordinator.items if i["TYPE"].upper() == "JALOUSIE"]
        if user_input is not None:
            return self.async_create_entry(
                data={
                    CONF_IMPORT_SCENES: bool(user_input.get(CONF_IMPORT_SCENES, True)),
                    CONF_CHANNEL_MODES: {
                        str(int(i["NUMBER"])): user_input[_channel_field(i)] for i in blinds
                    },
                    CONF_RELEASE_DELAY: float(user_input[CONF_RELEASE_DELAY]),
                    CONF_RESET_DELAY: float(user_input[CONF_RESET_DELAY]),
                }
            )
        mode_selector = SelectSelector(
            SelectSelectorConfig(
                options=CHANNEL_MODES,
                mode=SelectSelectorMode.DROPDOWN,
                translation_key="channel_mode",
            )
        )
        schema = {
            vol.Required(CONF_IMPORT_SCENES, default=import_scenes(self.config_entry)): bool,
        }
        for item in blinds:
            schema[
                vol.Required(
                    _channel_field(item),
                    default=channel_mode(self.config_entry, int(item["NUMBER"])),
                )
            ] = mode_selector
        schema[vol.Required(CONF_RELEASE_DELAY, default=release_delay(self.config_entry))] = (
            _seconds(10)
        )
        schema[vol.Required(CONF_RESET_DELAY, default=reset_delay(self.config_entry))] = _seconds(5)
        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema))
