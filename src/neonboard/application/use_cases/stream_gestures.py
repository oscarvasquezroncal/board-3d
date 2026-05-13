from __future__ import annotations

from collections.abc import AsyncIterator

from neonboard.application.services.event_bus import EventBus
from neonboard.domain.events import GestureEvent


class StreamGesturesUseCase:
    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def stream(self) -> AsyncIterator[GestureEvent]:
        queue = await self._event_bus.subscribe()
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            await self._event_bus.unsubscribe(queue)


__all__ = ["StreamGesturesUseCase"]
