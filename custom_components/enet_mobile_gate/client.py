"""Async eNet Mobile Gate protocol, ported from ioBroker.enet (MIT).

Each exchange uses a short-lived TCP connection, as the original gateway does.
No command is retried automatically: retrying could repeat a physical action.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

PORT = 9050
TERMINATOR = b"\r\n\r\n"


class GatewayError(Exception):
    """Gateway unavailable or returned an invalid response."""


class GatewayClient:
    def __init__(self, host: str, port: int = PORT, timeout: float = 5) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self._lock = asyncio.Lock()

    async def _exchange(self, command: str, response: str, **fields: Any) -> dict:
        async with self._lock:
            writer = None
            try:
                async with asyncio.timeout(self.timeout):
                    reader, writer = await asyncio.open_connection(
                        self.host, self.port, limit=1024 * 1024
                    )
                    payload = dict(
                        CMD=command, PROTOCOL="0.03", TIMESTAMP=str(int(time.time())), **fields
                    )
                    writer.write(json.dumps(payload, ensure_ascii=False).encode() + TERMINATOR)
                    await writer.drain()
                    while True:
                        message = json.loads((await reader.readuntil(TERMINATOR))[:-4])
                        if not isinstance(message, dict):
                            raise GatewayError("Expected a JSON object")
                        if message.get("CMD") == response:
                            return message
            except (
                OSError,
                TimeoutError,
                ValueError,
                asyncio.IncompleteReadError,
                asyncio.LimitOverrunError,
            ) as err:
                raise GatewayError(f"No valid {response} response") from err
            finally:
                if writer is not None:
                    writer.close()
                    try:
                        await writer.wait_closed()
                    except OSError:
                        pass

    async def project(self) -> dict:
        data = await self._exchange("PROJECT_LIST_GET", "PROJECT_LIST_RES")
        if not isinstance(data.get("ITEMS"), list) or not data.get("PROJECT_ID"):
            raise GatewayError("Invalid project list")
        try:
            for item in data["ITEMS"]:
                if not isinstance(item, dict) or not isinstance(item.get("TYPE"), str):
                    raise TypeError("Invalid channel")
                if item["TYPE"].upper() not in {"BINAER", "DIMMER", "JALOUSIE", "SCENE"}:
                    continue
                int(item["NUMBER"])
                if not isinstance(item.get("NAME"), str):
                    raise TypeError("Invalid channel name")
        except (KeyError, TypeError, ValueError) as err:
            raise GatewayError("Invalid project channel") from err
        return data

    async def states(self, channels: list[int]) -> dict[int, dict]:
        """Subscribe briefly and collect the initial pushed state of each channel."""
        if not channels:
            return {}
        async with self._lock:
            writer = None
            values: dict[int, dict] = {}
            try:
                async with asyncio.timeout(self.timeout):
                    reader, writer = await asyncio.open_connection(
                        self.host, self.port, limit=1024 * 1024
                    )
                    writer.write(
                        json.dumps(
                            {
                                "CMD": "ITEM_VALUE_SIGN_IN_REQ",
                                "PROTOCOL": "0.03",
                                "TIMESTAMP": str(int(time.time())),
                                "ITEMS": channels,
                            }
                        ).encode()
                        + TERMINATOR
                    )
                    await writer.drain()
                    while len(values) < len(set(channels)):
                        msg = json.loads((await reader.readuntil(TERMINATOR))[:-4])
                        if not isinstance(msg, dict):
                            raise GatewayError("Expected a JSON object")
                        if msg.get("CMD") != "ITEM_UPDATE_IND":
                            continue
                        for value in msg.get("VALUES", []):
                            number = int(value["NUMBER"])
                            if number in channels:
                                values[number] = value
                    return values
            except (TimeoutError, asyncio.IncompleteReadError) as err:
                if values:
                    return values
                raise GatewayError("No channel states received") from err
            except (
                OSError,
                ValueError,
                KeyError,
                TypeError,
                asyncio.LimitOverrunError,
            ) as err:
                raise GatewayError("Could not read all channel states") from err
            finally:
                if writer is not None:
                    writer.close()
                    try:
                        await writer.wait_closed()
                    except OSError:
                        pass

    async def set_value(self, number: int, state: str, value: int | None = None) -> None:
        if state not in {"ON", "OFF", "VALUE_DIMM", "VALUE_BLINDS"}:
            raise ValueError("Unsupported command")
        data: dict[str, Any] = {"NUMBER": number, "STATE": state}
        if value is not None:
            if not 0 <= value <= 100:
                raise ValueError("Level must be between 0 and 100")
            data["VALUE"] = value
        result = await self._exchange("ITEM_VALUE_SET", "ITEM_VALUE_RES", VALUES=[data])
        try:
            acknowledged = any(int(v.get("NUMBER", -1)) == number for v in result.get("VALUES", []))
        except (AttributeError, TypeError, ValueError) as err:
            raise GatewayError("Invalid command acknowledgement") from err
        if not acknowledged:
            raise GatewayError("Command acknowledgement missing channel")


def active_items(project: dict) -> list[dict]:
    return [
        item
        for item in project["ITEMS"]
        if str(item.get("TYPE", "")).upper() in {"BINAER", "DIMMER", "JALOUSIE"}
    ]


def level(state: dict) -> int | None:
    """-1 denotes unknown; never turn it into a false position of zero."""
    try:
        value = int(state["VALUE"])
    except (KeyError, TypeError, ValueError):
        return None
    return value if 0 <= value <= 100 else None
