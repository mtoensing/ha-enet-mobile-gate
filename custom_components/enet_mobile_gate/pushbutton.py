"""Push-button control for actuators without state feedback.

Observed with the eNet app on Gira Funkbus blind actuators (STATE ON = up):

  long press (full travel): {"STATE":"ON","LONG_CLICK":"ON"} ... {"STATE":"ON","LONG_CLICK":"OFF"}
  short press (step/stop):  {"STATE":"ON"}

Any short press stops a moving blind.

As these actuators never report a state, the controller keeps an assumed
open/closed state per channel from the last command (like MQTT "optimistic").
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from .client import GatewayClient, GatewayError

_LOGGER = logging.getLogger(__name__)


class PushButtonController:
    def __init__(self, client: GatewayClient, delay: float) -> None:
        self.client = client
        self.delay = delay
        self._pending: dict[int, tuple[bool, asyncio.Task]] = {}
        self._last: dict[int, bool] = {}
        self._closed: dict[int, bool] = {}
        self._listeners: dict[int, list[Callable[[], None]]] = {}

    # -- assumed state ---------------------------------------------------------

    def is_closed(self, number: int) -> bool | None:
        return self._closed.get(number)

    def restore(self, number: int, closed: bool) -> None:
        """Seed the assumed state, e.g. from the state before a restart."""
        self._closed.setdefault(number, closed)

    def add_listener(self, number: int, callback: Callable[[], None]) -> Callable[[], None]:
        self._listeners.setdefault(number, []).append(callback)
        return lambda: self._listeners[number].remove(callback)

    def _set_closed(self, number: int, closed: bool) -> None:
        if self._closed.get(number) == closed:
            return
        self._closed[number] = closed
        for callback in list(self._listeners.get(number, [])):
            callback()

    # -- commands --------------------------------------------------------------

    async def long_press(self, number: int, up: bool) -> None:
        """Press and hold, released automatically after the configured delay."""
        await self.release(number)
        self._last[number] = up
        await self.client.press(number, up, "ON")
        task = asyncio.create_task(self._release_later(number, up))
        self._pending[number] = (up, task)
        self._set_closed(number, not up)  # full travel: assume end position

    async def short_press(self, number: int, up: bool) -> None:
        await self.release(number)
        self._last[number] = up
        await self.client.press(number, up)
        # A step leaves the blind partly open; a step down from "closed" stays closed.
        if up or self._closed.get(number) is None:
            self._set_closed(number, False)

    async def stop(self, number: int) -> None:
        """Short press in the last direction (stops a moving blind)."""
        await self.release(number)
        await self.client.press(number, self._last.get(number, True))

    async def release(self, number: int) -> None:
        """Release a held button now instead of waiting for the timer."""
        pending = self._pending.pop(number, None)
        if pending is None:
            return
        up, task = pending
        if task.done():
            return
        task.cancel()
        await self.client.press(number, up, "OFF")

    async def _release_later(self, number: int, up: bool) -> None:
        await asyncio.sleep(self.delay)
        if self._pending.get(number, (None, None))[1] is asyncio.current_task():
            del self._pending[number]
        try:
            await self.client.press(number, up, "OFF")
        except GatewayError as err:
            _LOGGER.warning("Could not release channel %s: %s", number, err)

    def cancel_all(self) -> None:
        for _, task in self._pending.values():
            task.cancel()
        self._pending.clear()
