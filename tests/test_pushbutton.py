"""Push-button actuators (e.g. Gira Funkbus behind the radio bus converter)."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, PropertyMock, call, patch

import pytest
from homeassistant.components.cover import CoverEntityFeature
from homeassistant.core import HomeAssistant

from custom_components.enet_mobile_gate import GatewayCoordinator
from custom_components.enet_mobile_gate.button import GatewayStepButton
from custom_components.enet_mobile_gate.client import TERMINATOR, GatewayClient
from custom_components.enet_mobile_gate.config_flow import OptionsFlow
from custom_components.enet_mobile_gate.cover import GatewayCover
from custom_components.enet_mobile_gate.pushbutton import PushButtonController


def frame(message):
    import json

    return json.dumps(message).encode() + TERMINATOR


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "on,long_click,expected",
    [
        (True, None, {"STATE": "ON", "NUMBER": 18}),
        (False, None, {"STATE": "OFF", "NUMBER": 18}),
        (False, "ON", {"STATE": "OFF", "LONG_CLICK": "ON", "NUMBER": 18}),
        (True, "OFF", {"STATE": "ON", "LONG_CLICK": "OFF", "NUMBER": 18}),
    ],
)
async def test_press_frames_match_enet_app(on, long_click, expected):
    import json

    received = []

    async def connected(reader, writer):
        request = json.loads((await reader.readuntil(TERMINATOR))[:-4])
        received.append(request)
        writer.write(frame({"CMD": "ITEM_VALUE_RES", "VALUES": [{"NUMBER": "18", "STATE": "0"}]}))
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(connected, "127.0.0.1", 0)
    async with server:
        client = GatewayClient("127.0.0.1", server.sockets[0].getsockname()[1], timeout=0.5)
        await client.press(18, on, long_click)
    assert received[0]["CMD"] == "ITEM_VALUE_SET"
    assert received[0]["VALUES"] == [expected]
    assert list(received[0]["VALUES"][0]) == list(expected)  # same key order as the app


@pytest.mark.asyncio
async def test_long_press_releases_after_delay():
    client = SimpleNamespace(press=AsyncMock())
    controller = PushButtonController(client, 0.05)
    await controller.long_press(18, False)
    assert client.press.await_args_list == [call(18, False, "ON")]
    await asyncio.sleep(0.1)
    assert client.press.await_args_list == [call(18, False, "ON"), call(18, False, "OFF")]


@pytest.mark.asyncio
async def test_stop_while_held_releases_first_then_short_press():
    client = SimpleNamespace(press=AsyncMock())
    controller = PushButtonController(client, 5)
    await controller.long_press(18, True)
    await controller.stop(18)
    assert client.press.await_args_list == [
        call(18, True, "ON"),
        call(18, True, "OFF"),
        call(18, True),
    ]
    await asyncio.sleep(0.05)
    assert client.press.await_count == 3  # timer was cancelled, no second release


@pytest.mark.asyncio
async def test_stop_uses_last_direction():
    client = SimpleNamespace(press=AsyncMock())
    controller = PushButtonController(client, 5)
    await controller.short_press(18, False)
    await controller.stop(18)
    assert client.press.await_args_list[-1] == call(18, False)


def coordinator(options):
    return SimpleNamespace(
        gateway_device_id="gateway-device",
        config_entry=SimpleNamespace(
            unique_id="test", data={"invert_cover_position": True}, options=options
        ),
        data={},
        last_update_success=False,
        pushbutton=SimpleNamespace(
            long_press=AsyncMock(), short_press=AsyncMock(), stop=AsyncMock()
        ),
        client=SimpleNamespace(set_value=AsyncMock()),
        async_request_refresh=AsyncMock(),
    )


@pytest.mark.asyncio
async def test_pushbutton_cover():
    c = coordinator({"pushbutton_channels": [18]})
    cover = GatewayCover(c, {"NUMBER": 18, "NAME": "Kamin", "TYPE": "Jalousie"})
    assert cover.available  # no state feedback needed
    assert cover.assumed_state
    assert cover.current_cover_position is None
    assert cover.supported_features == (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
    )
    await cover.async_open_cover()
    c.pushbutton.long_press.assert_awaited_with(18, True)
    await cover.async_close_cover()
    c.pushbutton.long_press.assert_awaited_with(18, False)
    await cover.async_stop_cover()
    c.pushbutton.stop.assert_awaited_with(18)
    c.client.set_value.assert_not_awaited()


def test_regular_cover_unchanged():
    c = coordinator({"pushbutton_channels": [18]})
    cover = GatewayCover(c, {"NUMBER": 16, "NAME": "SchlaZi", "TYPE": "Jalousie"})
    assert not cover.assumed_state
    assert not cover.available  # still needs state feedback
    assert CoverEntityFeature.SET_POSITION in cover.supported_features


@pytest.mark.asyncio
async def test_step_buttons():
    c = coordinator({"pushbutton_channels": [18]})
    item = {"NUMBER": 18, "NAME": "Kamin", "TYPE": "Jalousie"}
    up = GatewayStepButton(c, item, "step_up")
    down = GatewayStepButton(c, item, "step_down")
    assert up.unique_id == "test_18_step_up"
    assert up.translation_key == "step_up"
    await up.async_press()
    c.pushbutton.short_press.assert_awaited_with(18, True)
    await down.async_press()
    c.pushbutton.short_press.assert_awaited_with(18, False)


async def test_coordinator_skips_pushbutton_channels(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    entry = SimpleNamespace(
        unique_id="gateway", async_on_unload=Mock(), options={"pushbutton_channels": [18]}
    )
    client = SimpleNamespace(states=AsyncMock(return_value={}))
    items = [
        {"NUMBER": 16, "TYPE": "Jalousie", "NAME": "SchlaZi"},
        {"NUMBER": 18, "TYPE": "Jalousie", "NAME": "Kamin"},
    ]
    c = GatewayCoordinator(hass, entry, client, {"ITEMS": items})
    registry = Mock()
    registry.async_get_entity_id.return_value = None
    with patch("custom_components.enet_mobile_gate.er.async_get", return_value=registry):
        await c._async_update_data()
    client.states.assert_awaited_once_with([16])


async def test_options_flow(tmp_path):
    items = [
        {"NUMBER": 16, "TYPE": "Jalousie", "NAME": "SchlaZi"},
        {"NUMBER": 18, "TYPE": "Jalousie", "NAME": "Kamin"},
        {"NUMBER": 19, "TYPE": "Jalousie", "NAME": "Sofaecke"},
        {"NUMBER": 20, "TYPE": "Binaer", "NAME": "Socket"},
    ]
    # Older option format: channel 18 was a push-button channel.
    entry = SimpleNamespace(
        options={"pushbutton_channels": [18]}, runtime_data=SimpleNamespace(items=items)
    )
    flow = OptionsFlow()
    flow.hass = HomeAssistant(str(tmp_path))
    with patch.object(OptionsFlow, "config_entry", new_callable=PropertyMock) as prop:
        prop.return_value = entry
        form = await flow.async_step_init()
        assert form["type"] == "form"
        defaults = {str(k): k.default() for k in form["data_schema"].schema}
        assert defaults == {
            "import_scenes": True,
            "16 – SchlaZi": "enet",
            "18 – Kamin": "buttons",  # migrated from the older option
            "19 – Sofaecke": "enet",
            "release_delay": 2.0,
            "reset_delay": 0.5,
        }
        result = await flow.async_step_init(
            {
                "import_scenes": False,
                "16 – SchlaZi": "enet",
                "18 – Kamin": "buttons",
                "19 – Sofaecke": "position",
                "release_delay": 1.5,
                "reset_delay": 0.8,
            }
        )
    assert result["type"] == "create_entry"
    assert result["data"] == {
        "import_scenes": False,
        "channel_modes": {"16": "enet", "18": "buttons", "19": "position"},
        "release_delay": 1.5,
        "reset_delay": 0.8,
    }


@pytest.mark.asyncio
async def test_assumed_state_like_mqtt_optimistic():
    client = SimpleNamespace(press=AsyncMock())
    controller = PushButtonController(client, 5)
    changes = []
    controller.add_listener(18, lambda: changes.append(controller.is_closed(18)))
    assert controller.is_closed(18) is None
    await controller.long_press(18, False)  # close
    assert controller.is_closed(18) is True
    await controller.stop(18)  # stop keeps the last assumption
    assert controller.is_closed(18) is True
    await controller.short_press(18, False)  # step down from closed stays closed
    assert controller.is_closed(18) is True
    await controller.short_press(18, True)  # step up: partly open
    assert controller.is_closed(18) is False
    await controller.long_press(18, True)  # open: already "open", no extra update
    assert changes == [True, False]
    controller.cancel_all()


@pytest.mark.asyncio
async def test_restore_does_not_override_newer_state():
    controller = PushButtonController(SimpleNamespace(press=AsyncMock()), 5)
    controller.restore(18, True)
    assert controller.is_closed(18) is True
    await controller.long_press(18, True)
    controller.restore(18, True)
    assert controller.is_closed(18) is False
    controller.cancel_all()


def test_cover_reports_assumed_state():
    c = coordinator({"pushbutton_channels": [18]})
    c.pushbutton = PushButtonController(SimpleNamespace(press=AsyncMock()), 5)
    cover = GatewayCover(c, {"NUMBER": 18, "NAME": "Kamin", "TYPE": "Jalousie"})
    assert cover.is_closed is None
    c.pushbutton.restore(18, True)
    assert cover.is_closed is True


@pytest.mark.parametrize(
    "position,expected",
    [
        (100, ("long_press", True)),
        (76, ("long_press", True)),
        (75, ("short_press", True)),
        (51, ("short_press", True)),
        (50, None),
        (49, ("short_press", False)),
        (25, ("short_press", False)),
        (24, ("long_press", False)),
        (0, ("long_press", False)),
    ],
)
def test_position_mode_thresholds(position, expected):
    from custom_components.enet_mobile_gate.cover import position_action

    assert position_action(position) == expected


@pytest.mark.asyncio
async def test_position_mode_cover():
    c = coordinator({"channel_modes": {"19": "position"}, "reset_delay": 0.5})
    cover = GatewayCover(c, {"NUMBER": 19, "NAME": "Sofaecke", "TYPE": "Jalousie"})
    cover.hass = Mock()
    cover.async_write_ha_state = Mock()
    assert cover.available
    assert cover.assumed_state
    assert cover.current_cover_position == 50
    assert cover.is_closed is False
    assert CoverEntityFeature.SET_POSITION in cover.supported_features
    assert CoverEntityFeature.STOP in cover.supported_features

    scheduled = []
    with patch(
        "custom_components.enet_mobile_gate.cover.async_call_later",
        side_effect=lambda hass, delay, action: scheduled.append((delay, action)) or Mock(),
    ):
        await cover.async_set_cover_position(position=60)
        c.pushbutton.short_press.assert_awaited_with(19, True)
        assert cover.current_cover_position == 60  # target shown briefly
        await cover.async_set_cover_position(position=10)
        c.pushbutton.long_press.assert_awaited_with(19, False)
        await cover.async_open_cover()
        c.pushbutton.long_press.assert_awaited_with(19, True)
        assert cover.current_cover_position == 100
    assert scheduled[-1][0] == 0.5
    scheduled[-1][1](None)  # reset timer fires
    assert cover.current_cover_position == 50
    c.client.set_value.assert_not_awaited()


@pytest.mark.asyncio
async def test_position_mode_rest_position_sends_nothing():
    c = coordinator({"channel_modes": {"19": "position"}})
    cover = GatewayCover(c, {"NUMBER": 19, "NAME": "Sofaecke", "TYPE": "Jalousie"})
    cover.hass = Mock()
    cover.async_write_ha_state = Mock()
    with patch("custom_components.enet_mobile_gate.cover.async_call_later", return_value=Mock()):
        await cover.async_set_cover_position(position=50)
    c.pushbutton.short_press.assert_not_awaited()
    c.pushbutton.long_press.assert_not_awaited()


async def test_step_buttons_only_in_buttons_mode():
    from custom_components.enet_mobile_gate import button

    items = [
        {"NUMBER": 16, "TYPE": "Jalousie", "NAME": "SchlaZi"},
        {"NUMBER": 18, "TYPE": "Jalousie", "NAME": "Kamin"},
        {"NUMBER": 19, "TYPE": "Jalousie", "NAME": "Sofaecke"},
    ]
    options = {"channel_modes": {"16": "enet", "18": "buttons", "19": "position"}}
    c = coordinator(options)
    c.items = items
    entry = SimpleNamespace(entry_id="e1", options=options, runtime_data=c)
    added = []
    with (
        patch.object(button.er, "async_get", return_value=Mock()),
        patch.object(button.er, "async_entries_for_config_entry", return_value=[]),
    ):
        await button.async_setup_entry(Mock(), entry, lambda ents: added.extend(ents))
    assert sorted(e.unique_id for e in added) == ["test_18_step_down", "test_18_step_up"]


async def test_coordinator_skips_both_pushbutton_modes(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    entry = SimpleNamespace(
        unique_id="gateway",
        async_on_unload=Mock(),
        options={"channel_modes": {"16": "enet", "18": "buttons", "19": "position"}},
    )
    client = SimpleNamespace(states=AsyncMock(return_value={}))
    items = [{"NUMBER": n, "TYPE": "Jalousie", "NAME": str(n)} for n in (16, 18, 19)]
    c = GatewayCoordinator(hass, entry, client, {"ITEMS": items})
    registry = Mock()
    registry.async_get_entity_id.return_value = None
    with patch("custom_components.enet_mobile_gate.er.async_get", return_value=registry):
        await c._async_update_data()
    client.states.assert_awaited_once_with([16])
