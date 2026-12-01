"""Disabled channels must not participate in gateway polling."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.core import HomeAssistant

from custom_components.enet_mobile_gate import GatewayCoordinator
from custom_components.enet_mobile_gate.const import DOMAIN
from custom_components.enet_mobile_gate.switch import GatewaySwitch


async def test_disabled_channel_and_reenable(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    entry = SimpleNamespace(unique_id="gateway", async_on_unload=Mock())
    client = SimpleNamespace(states=AsyncMock(return_value={17: {"STATE": "ON"}}))
    items = [
        {"NUMBER": 16, "TYPE": "Binaer", "NAME": "Socket"},
        {"NUMBER": 17, "TYPE": "Jalousie", "NAME": "Blind"},
    ]
    coordinator = GatewayCoordinator(hass, entry, client, {"ITEMS": items})
    socket = SimpleNamespace(disabled=True)
    registry = Mock()
    registry.async_get_entity_id.side_effect = lambda platform, domain, uid: (
        "switch.socket" if uid == "gateway_16" else None
    )
    registry.async_get.return_value = socket
    with patch("custom_components.enet_mobile_gate.er.async_get", return_value=registry):
        await coordinator._async_update_data()
        client.states.assert_awaited_once_with([17])
        socket.disabled = False
        await coordinator._async_update_data()
        client.states.assert_awaited_with([16, 17])
        socket.disabled = True
        coordinator.items = [items[0]]
        client.states.reset_mock()
        assert await coordinator._async_update_data() == {}
        client.states.assert_not_awaited()


def test_channel_device_preserves_entity_identity():
    coordinator = SimpleNamespace(
        config_entry=SimpleNamespace(unique_id="gateway"), gateway_device_id="gateway-device"
    )
    socket = GatewaySwitch(coordinator, {"NUMBER": 16, "TYPE": "Binaer", "NAME": "Socket"})
    assert socket.unique_id == "gateway_16"
    assert socket.device_info["identifiers"] == {(DOMAIN, "gateway_16")}
    assert socket.device_info["via_device_id"] == "gateway-device"
    assert socket.device_info["name"] == "Socket"
