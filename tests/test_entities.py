"""Test entity mapping against real Home Assistant classes."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.enet_mobile_gate.cover import GatewayCover
from custom_components.enet_mobile_gate.light import GatewayLight
from custom_components.enet_mobile_gate.switch import GatewaySwitch


def coordinator(value="29", state="ON", invert=True):
    return SimpleNamespace(
        gateway_device_id="gateway-device",
        config_entry=SimpleNamespace(unique_id="test", data={"invert_cover_position": invert}),
        project={"FIRMWARE": "0.91"},
        data={16: {"VALUE": value, "STATE": state}},
        client=SimpleNamespace(set_value=AsyncMock()),
        async_request_refresh=AsyncMock(),
        last_update_success=True,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("invert,expected", [(True, 71), (False, 29)])
async def test_cover_mapping(invert, expected):
    c = coordinator(invert=invert)
    cover = GatewayCover(c, {"NUMBER": 16, "NAME": "Blind"})
    assert cover.current_cover_position == expected
    await cover.async_set_cover_position(position=75)
    c.client.set_value.assert_awaited_once_with(16, "VALUE_BLINDS", 25 if invert else 75)
    await cover.async_open_cover()
    assert c.client.set_value.call_args.args == (16, "VALUE_BLINDS", 0 if invert else 100)
    await cover.async_close_cover()
    assert c.client.set_value.call_args.args == (16, "VALUE_BLINDS", 100 if invert else 0)


def test_unknown_cover_and_switch():
    c = coordinator(value="-1", state="UNDEFINED")
    assert GatewayCover(c, {"NUMBER": 16, "NAME": "Blind"}).is_closed is None
    assert GatewaySwitch(c, {"NUMBER": 16, "NAME": "Socket"}).is_on is None


@pytest.mark.asyncio
async def test_dimmer_scaling():
    c = coordinator(value="100")
    light = GatewayLight(c, {"NUMBER": 16, "NAME": "Dimmer"})
    assert light.brightness == 255
    await light.async_turn_on(brightness=128)
    c.client.set_value.assert_awaited_once_with(16, "VALUE_DIMM", 50)


def test_missing_channel_is_unavailable_without_affecting_other_channels():
    c = coordinator()
    known = GatewaySwitch(c, {"NUMBER": 16, "NAME": "Socket"})
    missing = GatewaySwitch(c, {"NUMBER": 17, "NAME": "Other socket"})
    assert known.available
    assert not missing.available
    c.last_update_success = False
    assert not known.available
