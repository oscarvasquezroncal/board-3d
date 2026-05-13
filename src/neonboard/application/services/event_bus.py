from __future__ import annotations

import asyncio

from neonboard.domain.events import GestureEvent


class EventBus:
    def __init__(self, queue_size: int = 32) -> None:
        self._queue_size = queue_size
        self._subscribers: set[asyncio.Queue[GestureEvent]] = set()
        self._lock = asyncio.Lock()

    async def subscribe(self) -> asyncio.Queue[GestureEvent]:
        queue: asyncio.Queue[GestureEvent] = asyncio.Queue(maxsize=self._queue_size)
        async with self._lock:
            self._subscribers.add(queue)
        return queue

    async def unsubscribe(self, queue: asyncio.Queue[GestureEvent]) -> None:
        async with self._lock:
            self._subscribers.discard(queue)

    async def publish(self, event: GestureEvent) -> None:
        async with self._lock:
            targets = tuple(self._subscribers)
        for queue in targets:
            self._enqueue_drop_oldest(queue, event)

    @staticmethod
    def _enqueue_drop_oldest(queue: asyncio.Queue[GestureEvent], event: GestureEvent) -> None:
        try:
            queue.put_nowait(event)
        except asyncio.QueueFull:
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                return

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)


__all__ = ["EventBus"]
