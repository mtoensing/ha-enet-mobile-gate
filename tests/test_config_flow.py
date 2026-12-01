"""Validate config flow results using Home Assistant's real flow class."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntries
from homeassistant.core import HomeAssistant

from custom_components.enet_mobile_gate.client import GatewayError
from custom_components.enet_mobile_gate.config_flow import ConfigFlow


@pytest.mark.asyncio
async def test_connect_failure_shows_form(tmp_path):
    flow = ConfigFlow()
    flow.hass = HomeAssistant(str(tmp_path))
    flow.hass.config_entries = ConfigEntries(flow.hass, {})
    with patch(
        "custom_components.enet_mobile_gate.config_flow.GatewayClient.project",
        new=AsyncMock(side_effect=GatewayError("offline")),
    ):
        result = await flow.async_step_user({"host": "127.0.0.1", "port": 9050})
    assert result["type"] == "form"
    assert result["errors"] == {"base": "cannot_connect"}


@pytest.mark.asyncio
async def test_success_creates_entry(tmp_path):
    flow = ConfigFlow()
    flow.hass = HomeAssistant(str(tmp_path))
    flow.hass.config_entries = ConfigEntries(flow.hass, {})
    flow.context = {"source": "user"}
    with patch(
        "custom_components.enet_mobile_gate.config_flow.GatewayClient.project",
        new=AsyncMock(return_value={"PROJECT_ID": "267", "ITEMS": []}),
    ):
        result = await flow.async_step_user({"host": "127.0.0.1", "port": 9050})
    assert result["type"] == "create_entry"
    assert result["data"]["host"] == "127.0.0.1"
    assert flow.unique_id == "127.0.0.1:267"


@pytest.mark.parametrize(
    "project_id,error", [("267", None), ("other", "wrong_project"), (None, "cannot_connect")]
)
async def test_reconfigure_preserves_identity(tmp_path, project_id, error):
    from types import SimpleNamespace
    from unittest.mock import Mock

    flow = ConfigFlow()
    flow.hass = HomeAssistant(str(tmp_path))
    entry = SimpleNamespace(
        entry_id="existing",
        unique_id="old-host:267",
        data={"host": "old-host", "port": 9050},
    )
    client = AsyncMock(return_value={"PROJECT_ID": project_id, "ITEMS": []})
    if project_id is None:
        client.side_effect = GatewayError("offline")
    update = Mock(return_value={"type": "abort", "reason": "reconfigure_successful"})
    with (
        patch.object(flow, "_get_reconfigure_entry", return_value=entry),
        patch.object(flow, "_async_current_entries", return_value=[entry]),
        patch.object(flow, "async_update_reload_and_abort", update),
        patch("custom_components.enet_mobile_gate.config_flow.GatewayClient.project", client),
    ):
        result = await flow.async_step_reconfigure({"host": " new-host ", "port": 9050})
    if error:
        assert result["errors"] == {"base": error}
        update.assert_not_called()
    else:
        assert result["reason"] == "reconfigure_successful"
        update.assert_called_once_with(
            entry, data_updates={"host": "new-host", "port": 9050, "project_id": "267"}
        )
        assert entry.unique_id == "old-host:267"
