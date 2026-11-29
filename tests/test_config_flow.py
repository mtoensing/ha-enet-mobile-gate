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
