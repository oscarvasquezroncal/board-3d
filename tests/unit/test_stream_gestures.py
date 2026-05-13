from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest

from neonboard.application.services.event_bus import EventBus
from neonboard.application.use_cases.stream_gestures import StreamGesturesUseCase
from neonboard.domain.events import FigureClearEvent, GestureEvent


@pytest.mark.asyncio
async def test_stream_yields_published_events() -> None:
    bus = EventBus()
    use_case = StreamGesturesUseCase(bus)
    stream = use_case.stream()

    consumer_task = asyncio.create_task(_collect(stream, count=2))
    await asyncio.sleep(0.05)
    figure_id = uuid4()
    await bus.publish(FigureClearEvent(timestamp_ms=1.0, figure_id=figure_id))
    await bus.publish(FigureClearEvent(timestamp_ms=2.0, figure_id=figure_id))

    collected = await asyncio.wait_for(consumer_task, timeout=1.0)
    assert [e.timestamp_ms for e in collected] == [1.0, 2.0]


async def _collect(stream: AsyncIterator[GestureEvent], count: int) -> list[GestureEvent]:
    out: list[GestureEvent] = []
    async for event in stream:
        out.append(event)
        if len(out) >= count:
            break
    return out
