"""What the system sends to the app at any time, even before the app reads it. Not a public API."""

import asyncio
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Generic, TypeVar

T = TypeVar("T")


class Inbox(Generic[T]):
    """Filled from any thread, read in the event loop. Without a reader, it keeps all."""

    def __init__(self) -> None:
        """Empty."""
        self._lock = threading.Lock()
        self._waiting: list[T] = []
        self._readers: list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[T]]] = []

    def put(self, item: T) -> None:
        """For each reader, else for the next one."""
        with self._lock:
            for loop, queue in self._readers:
                loop.call_soon_threadsafe(queue.put_nowait, item)
            if not self._readers:
                self._waiting.append(item)

    @asynccontextmanager
    async def read(self) -> AsyncIterator[AsyncIterator[T]]:
        """What came before, then what comes."""
        queue: asyncio.Queue[T] = asyncio.Queue()
        reader = (asyncio.get_running_loop(), queue)
        with self._lock:
            for item in self._waiting:
                queue.put_nowait(item)
            self._waiting.clear()
            self._readers.append(reader)

        async def items() -> AsyncIterator[T]:
            while True:
                yield await queue.get()

        try:
            yield items()
        finally:
            with self._lock:
                self._readers.remove(reader)
