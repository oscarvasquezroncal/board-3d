from __future__ import annotations

import asyncio
from contextlib import suppress
from typing import Any
from uuid import UUID

from loguru import logger
from pydantic import TypeAdapter, ValidationError

from neonboard.application.services.event_bus import EventBus
from neonboard.application.services.shape_recognizer import recognize
from neonboard.domain.events import (
    FigureClearEvent,
    FigureUpdatedEvent,
    GestureEvent,
    RotationDeltaEvent,
    ShapeRecognizedEvent,
    StrokeEndEvent,
    StrokePointEvent,
    StrokeStartEvent,
    ZoomDeltaEvent,
)
from neonboard.domain.figure import Figure
from neonboard.domain.stroke import Stroke

_event_adapter: TypeAdapter[GestureEvent] = TypeAdapter(GestureEvent)


class FigureService:
    def __init__(
        self,
        event_bus: EventBus,
        figure_id: UUID | None = None,
        recognition_debounce_ms: int = 250,
    ) -> None:
        self._event_bus = event_bus
        self._figure = Figure(id=figure_id) if figure_id is not None else Figure()
        self._task: asyncio.Task[None] | None = None
        self._pending_recognition: asyncio.Task[None] | None = None
        self._debounce_seconds = recognition_debounce_ms / 1000.0
        self._shapes_recognized = 0

    @property
    def figure(self) -> Figure:
        return self._figure

    @property
    def shapes_recognized_total(self) -> int:
        return self._shapes_recognized

    def apply(self, event: GestureEvent) -> None:
        if isinstance(event, StrokeStartEvent):
            self._ensure_figure(event.figure_id)
            stroke = Stroke(
                id=event.stroke_id,
                points=(event.point,),
                created_at_ms=event.timestamp_ms,
            )
            self._figure = self._figure.with_added_element(stroke)
        elif isinstance(event, StrokePointEvent):
            self._ensure_figure(event.figure_id)
            last_stroke = self._find_last_stroke(event.stroke_id)
            if last_stroke is not None:
                appended = last_stroke.with_appended_point(event.point)
                self._figure = self._figure.with_updated_last_stroke(appended)
        elif isinstance(event, StrokeEndEvent):
            self._ensure_figure(event.figure_id)
        elif isinstance(event, FigureClearEvent):
            self._ensure_figure(event.figure_id)
            self._figure = self._figure.cleared()
        elif isinstance(event, RotationDeltaEvent):
            self._ensure_figure(event.figure_id)
            self._figure = self._figure.with_rotation_delta(event.delta_yaw)
        elif isinstance(event, ZoomDeltaEvent):
            self._ensure_figure(event.figure_id)
            self._figure = self._figure.with_target_scale(event.target_scale)
        elif isinstance(event, ShapeRecognizedEvent):
            self._ensure_figure(event.figure_id)
            self._figure = self._figure.with_replaced_element(
                event.replaced_stroke_id, event.primitive
            )

    async def apply_event(self, raw: Any) -> GestureEvent | None:
        try:
            event = _event_adapter.validate_python(raw)
        except ValidationError as exc:
            logger.warning(f"figure | invalid event payload: {exc}")
            return None
        self.apply(event)
        await self._maybe_emit_figure_updated(event)
        self._schedule_recognition_if_needed(event)
        return event

    def _ensure_figure(self, figure_id: UUID) -> None:
        if self._figure.id != figure_id:
            self._figure = Figure(id=figure_id)

    def _find_last_stroke(self, stroke_id: UUID) -> Stroke | None:
        for element in reversed(self._figure.elements):
            if isinstance(element, Stroke) and element.id == stroke_id:
                return element
        return None

    async def start(self) -> None:
        if self._task is not None:
            return
        self._task = asyncio.create_task(self._consume(), name="figure-service")

    async def stop(self) -> None:
        if self._pending_recognition is not None:
            self._pending_recognition.cancel()
            with suppress(asyncio.CancelledError):
                await self._pending_recognition
            self._pending_recognition = None
        if self._task is None:
            return
        self._task.cancel()
        with suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    async def _consume(self) -> None:
        queue = await self._event_bus.subscribe()
        try:
            while True:
                event = await queue.get()
                self.apply(event)
                self._schedule_recognition_if_needed(event)
        finally:
            await self._event_bus.unsubscribe(queue)

    def _schedule_recognition_if_needed(self, event: GestureEvent) -> None:
        if isinstance(event, StrokeStartEvent):
            self._cancel_pending_recognition()
        elif isinstance(event, StrokeEndEvent):
            self._cancel_pending_recognition()
            self._pending_recognition = asyncio.create_task(
                self._delayed_recognize(event.figure_id, event.stroke_id),
                name="shape-recognition",
            )
        elif isinstance(event, FigureClearEvent):
            self._cancel_pending_recognition()

    def _cancel_pending_recognition(self) -> None:
        task = self._pending_recognition
        if task is not None and not task.done():
            task.cancel()
        self._pending_recognition = None

    async def _delayed_recognize(self, figure_id: UUID, stroke_id: UUID) -> None:
        try:
            await asyncio.sleep(self._debounce_seconds)
        except asyncio.CancelledError:
            return

        if self._figure.id != figure_id:
            return
        stroke = self._figure.find_stroke(stroke_id)
        if stroke is None or len(stroke.points) < 4:
            return

        primitive = recognize(stroke.points)
        if primitive is None:
            return

        shape_event = ShapeRecognizedEvent(
            timestamp_ms=stroke.created_at_ms,
            figure_id=figure_id,
            replaced_stroke_id=stroke_id,
            primitive=primitive,
        )
        self.apply(shape_event)
        self._shapes_recognized += 1
        logger.info(
            f"figure | shape recognized {primitive.type} stroke={stroke_id}"
        )
        await self._event_bus.publish(shape_event)
        await self._publish_figure_updated(stroke.created_at_ms)

    async def _maybe_emit_figure_updated(self, event: GestureEvent) -> None:
        if isinstance(
            event,
            (StrokeEndEvent, FigureClearEvent, ShapeRecognizedEvent),
        ):
            await self._publish_figure_updated(event.timestamp_ms)

    async def _publish_figure_updated(self, timestamp_ms: float) -> None:
        update = FigureUpdatedEvent(
            timestamp_ms=timestamp_ms,
            figure_id=self._figure.id,
            elements_count=len(self._figure.elements),
            rotation_y=self._figure.rotation_y,
            scale=self._figure.scale,
        )
        await self._event_bus.publish(update)


__all__ = ["FigureService"]
