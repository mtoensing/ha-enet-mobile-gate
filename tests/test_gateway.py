"""Protocol tests using an actual local TCP server; never touch real devices."""

import asyncio
import json
from contextlib import asynccontextmanager

import pytest

from custom_components.enet_mobile_gate.client import (
    TERMINATOR,
    GatewayClient,
    GatewayError,
    active_items,
    level,
)


@asynccontextmanager
async def gateway(handler):
    async def connected(reader, writer):
        try:
            request = json.loads((await reader.readuntil(TERMINATOR))[:-4])
            await handler(request, writer)
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(connected, "127.0.0.1", 0)
    async with server:
        yield GatewayClient("127.0.0.1", server.sockets[0].getsockname()[1], timeout=0.2)


def frame(message):
    return json.dumps(message).encode() + TERMINATOR


@pytest.mark.asyncio
async def test_fragmented_project():
    async def handler(request, writer):
        assert request["CMD"] == "PROJECT_LIST_GET"
        assert request["PROTOCOL"] == "0.03"
        data = frame({"CMD": "PROJECT_LIST_RES", "PROJECT_ID": "267", "ITEMS": []})
        writer.write(data[:13])
        await writer.drain()
        await asyncio.sleep(0.01)
        writer.write(data[13:])
        await writer.drain()

    async with gateway(handler) as client:
        assert (await client.project())["PROJECT_ID"] == "267"


@pytest.mark.asyncio
async def test_coalesced_updates_and_string_ids():
    async def handler(request, writer):
        assert request["ITEMS"] == [16, 25]
        writer.write(
            frame({"CMD": "ITEM_VALUE_SIGN_IN_RES", "ITEMS": [16, 25]})
            + frame(
                {
                    "CMD": "ITEM_UPDATE_IND",
                    "VALUES": [
                        {"NUMBER": "25", "VALUE": "-1", "STATE": "UNDEFINED"},
                        {"NUMBER": "16", "VALUE": "29", "STATE": "ON"},
                    ],
                }
            )
        )
        await writer.drain()

    async with gateway(handler) as client:
        states = await client.states([16, 25])
        assert level(states[16]) == 29
        assert level(states[25]) is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "state,value", [("ON", None), ("OFF", None), ("VALUE_DIMM", 37), ("VALUE_BLINDS", 100)]
)
async def test_command_wire_format(state, value):
    async def handler(request, writer):
        expected = {"NUMBER": 16, "STATE": state}
        if value is not None:
            expected["VALUE"] = value
        assert request["CMD"] == "ITEM_VALUE_SET"
        assert request["VALUES"] == [expected]
        writer.write(frame({"CMD": "ITEM_VALUE_RES", "VALUES": [{"NUMBER": "16", "STATE": "ON"}]}))
        await writer.drain()

    async with gateway(handler) as client:
        await client.set_value(16, state, value)


@pytest.mark.asyncio
async def test_disconnect_is_error_and_next_connection_recovers():
    attempts = 0

    async def handler(request, writer):
        nonlocal attempts
        attempts += 1
        if attempts > 1:
            writer.write(frame({"CMD": "PROJECT_LIST_RES", "PROJECT_ID": "1", "ITEMS": []}))
            await writer.drain()

    async with gateway(handler) as client:
        with pytest.raises(GatewayError):
            await client.project()
        assert (await client.project())["PROJECT_ID"] == "1"
        assert attempts == 2


@pytest.mark.asyncio
async def test_malformed_json():
    async def handler(request, writer):
        writer.write(b"invalid" + TERMINATOR)
        await writer.drain()

    async with gateway(handler) as client:
        with pytest.raises(GatewayError):
            await client.project()


@pytest.mark.asyncio
async def test_missing_channel_preserves_other_states():
    async def handler(request, writer):
        writer.write(frame({"CMD": "ITEM_UPDATE_IND", "VALUES": [{"NUMBER": 16, "VALUE": "0"}]}))
        await writer.drain()
        await asyncio.sleep(0.3)

    async with gateway(handler) as client:
        assert await client.states([16, 17]) == {16: {"NUMBER": 16, "VALUE": "0"}}


def test_filter_types_and_unknown_values():
    items = [{"TYPE": x} for x in ["Scene", "NONE", "Binaer", "Jalousie", "Dimmer"]]
    assert len(active_items({"ITEMS": items})) == 3
    for state in [{}, {"VALUE": "-1"}, {"VALUE": "255"}, {"VALUE": None}]:
        assert level(state) is None


@pytest.mark.parametrize("values", [None, [None], [{"NUMBER": "invalid"}]])
async def test_invalid_acknowledgement_is_gateway_error(values):
    async def handler(request, writer):
        writer.write(frame({"CMD": "ITEM_VALUE_RES", "VALUES": values}))
        await writer.drain()

    async with gateway(handler) as client:
        with pytest.raises(GatewayError):
            await client.set_value(16, "ON")


async def test_no_channel_states_is_error():
    async def handler(request, writer):
        writer.write(frame({"CMD": "ITEM_UPDATE_IND", "VALUES": []}))
        await writer.drain()

    async with gateway(handler) as client:
        with pytest.raises(GatewayError):
            await client.states([16])


@pytest.mark.asyncio
async def test_used_channels():
    async def handler(request, writer):
        assert request["CMD"] == "GET_CHANNEL_INFO_ALL_REQ"
        devices = [0] * 40
        for number in (16, 17, 24):
            devices[number] = 1
        writer.write(frame({"CMD": "GET_CHANNEL_INFO_ALL_RES", "DEVICES": devices}))
        await writer.drain()

    async with gateway(handler) as client:
        assert await client.used_channels() == {16, 17, 24}


@pytest.mark.asyncio
async def test_used_channels_invalid():
    async def handler(request, writer):
        writer.write(frame({"CMD": "GET_CHANNEL_INFO_ALL_RES"}))
        await writer.drain()

    async with gateway(handler) as client:
        with pytest.raises(GatewayError):
            await client.used_channels()


@pytest.mark.asyncio
async def test_sign_in_rejected_by_gateway():
    async def handler(request, writer):
        assert request["CMD"] == "ITEM_VALUE_SIGN_IN_REQ"
        writer.write(frame({"CMD": "INDICATION", "STATE": -12}))
        await writer.drain()
        await asyncio.sleep(1)

    async with gateway(handler) as client:
        with pytest.raises(GatewayError, match="rejected channel sign-in"):
            await client.states([16, 23, 42])


def test_active_items_only_used_channels():
    project = {
        "ITEMS": [
            {"NUMBER": 0, "NAME": "Szene 1", "TYPE": "Scene"},
            {"NUMBER": 16, "NAME": "SchlaZi", "TYPE": "Jalousie"},
            {"NUMBER": 23, "NAME": "Funktion", "TYPE": "Jalousie"},
            {"NUMBER": 42, "NAME": "MasterDimmen", "TYPE": "Binaer"},
        ]
    }
    assert [i["NUMBER"] for i in active_items(project)] == [16, 23, 42]
    assert [i["NUMBER"] for i in active_items(project, {16, 17})] == [16]


@pytest.mark.asyncio
async def test_silent_channels_after_sign_in_do_not_fail():
    """Channels that never report must not block setup; a confirmed sign-in is enough."""

    async def handler(request, writer):
        assert request["CMD"] == "ITEM_VALUE_SIGN_IN_REQ"
        writer.write(frame({"CMD": "ITEM_VALUE_SIGN_IN_RES", "ITEMS": request["ITEMS"]}))
        await writer.drain()
        await asyncio.sleep(1)

    async with gateway(handler) as client:
        assert await client.states([17, 18]) == {}


@pytest.mark.asyncio
async def test_partial_states_after_sign_in():
    async def handler(request, writer):
        writer.write(frame({"CMD": "ITEM_VALUE_SIGN_IN_RES", "ITEMS": request["ITEMS"]}))
        writer.write(frame({"CMD": "ITEM_UPDATE_IND", "VALUES": [{"NUMBER": "16", "VALUE": "40"}]}))
        await writer.drain()
        await asyncio.sleep(1)

    async with gateway(handler) as client:
        assert await client.states([16, 18]) == {16: {"NUMBER": "16", "VALUE": "40"}}


@pytest.mark.asyncio
async def test_no_answer_at_all_still_fails():
    async def handler(request, writer):
        await asyncio.sleep(1)

    async with gateway(handler) as client:
        with pytest.raises(GatewayError, match="No channel states received"):
            await client.states([16])
