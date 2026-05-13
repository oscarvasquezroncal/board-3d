from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest

from neonboard.application.services.event_bus import EventBus
from neonboard.domain.events import FigureClearEvent, RotationDeltaEvent


def _clear(ts: float = 0.0) -> FigureClearEvent:
    return FigureClearEvent(timestamp_ms=ts, figure_id=uuid4())


@pytest.mark.asyncio
async def test_subscriber_receives_published_event() -> None:
    bus = EventBus()
    queue = await bus.subscribe()
    event = _clear(1.0)
    await bus.publish(event)
    received = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert received.timestamp_ms == 1.0
    assert received.type == "figure_clear"


@pytest.mark.asyncio
async def test_fan_out_to_many_subscribers() -> None:
    bus = EventBus()
    queues = [await bus.subscribe() for _ in range(4)]
    figure_id = uuid4()
    await bus.publish(
        RotationDeltaEvent(timestamp_ms=5.0, figure_id=figure_id, delta_yaw=0.1)
    )
    for queue in queues:
        received = await asyncio.wait_for(queue.get(), timeout=1.0)
        assert received.type == "rotation_delta"


@pytest.mark.asyncio
async def test_unsubscribe_drops_queue() -> None:
    bus = EventBus()
    queue = await bus.subscribe()
    assert bus.subscriber_count == 1
    await bus.unsubscribe(queue)
    assert bus.subscriber_count == 0


@pytest.mark.asyncio
async def test_full_queue_drops_oldest() -> None:
    bus = EventBus(queue_size=2)
    queue = await bus.subscribe()
    for i in range(5):
        await bus.publish(_clear(float(i)))
    drained: list[float] = []
    while not queue.empty():
        drained.append(queue.get_nowait().timestamp_ms)
    assert len(drained) == 2
    assert drained[-1] == 4.0


@pytest.mark.asyncio
async def test_publish_without_subscribers_is_noop() -> None:
    bus = EventBus()
    await bus.publish(_clear())
    assert bus.subscriber_count == 0
