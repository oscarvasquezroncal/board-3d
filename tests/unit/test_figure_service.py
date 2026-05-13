from __future__ import annotations

from uuid import uuid4

from neonboard.application.services.event_bus import EventBus
from neonboard.application.services.figure_service import FigureService
from neonboard.domain.events import (
    FigureClearEvent,
    RotationDeltaEvent,
    ShapeRecognizedEvent,
    StrokeEndEvent,
    StrokePointEvent,
    StrokeStartEvent,
    ZoomDeltaEvent,
)
from neonboard.domain.primitives import Circle
from neonboard.domain.stroke import Point2D, Stroke


def test_figure_service_accumulates_strokes() -> None:
    figure_id = uuid4()
    stroke_id_a = uuid4()
    stroke_id_b = uuid4()
    service = FigureService(EventBus(), figure_id=figure_id)

    service.apply(
        StrokeStartEvent(
            timestamp_ms=0.0,
            figure_id=figure_id,
            stroke_id=stroke_id_a,
            point=Point2D(x=0.1, y=0.1),
        )
    )
    service.apply(
        StrokePointEvent(
            timestamp_ms=10.0,
            figure_id=figure_id,
            stroke_id=stroke_id_a,
            point=Point2D(x=0.2, y=0.2),
        )
    )
    service.apply(StrokeEndEvent(timestamp_ms=20.0, figure_id=figure_id, stroke_id=stroke_id_a))

    service.apply(
        StrokeStartEvent(
            timestamp_ms=30.0,
            figure_id=figure_id,
            stroke_id=stroke_id_b,
            point=Point2D(x=0.5, y=0.5),
        )
    )

    fig = service.figure
    strokes = [e for e in fig.elements if isinstance(e, Stroke)]
    assert len(strokes) == 2
    assert strokes[0].id == stroke_id_a
    assert len(strokes[0].points) == 2
    assert strokes[0].points[-1] == Point2D(x=0.2, y=0.2)
    assert strokes[1].id == stroke_id_b


def test_figure_clear_event_resets_figure() -> None:
    figure_id = uuid4()
    stroke_id = uuid4()
    service = FigureService(EventBus(), figure_id=figure_id)
    service.apply(
        StrokeStartEvent(
            timestamp_ms=0.0,
            figure_id=figure_id,
            stroke_id=stroke_id,
            point=Point2D(x=0.5, y=0.5),
        )
    )
    service.apply(RotationDeltaEvent(timestamp_ms=10.0, figure_id=figure_id, delta_yaw=0.7))
    service.apply(ZoomDeltaEvent(timestamp_ms=20.0, figure_id=figure_id, target_scale=2.5))

    assert len(service.figure.elements) == 1
    assert service.figure.rotation_y == 0.7
    assert service.figure.scale == 2.5

    service.apply(FigureClearEvent(timestamp_ms=30.0, figure_id=figure_id))
    fig = service.figure
    assert fig.elements == ()
    assert fig.rotation_y == 0.0
    assert fig.scale == 1.0


def test_stroke_point_for_unknown_stroke_id_is_ignored() -> None:
    figure_id = uuid4()
    service = FigureService(EventBus(), figure_id=figure_id)
    service.apply(
        StrokePointEvent(
            timestamp_ms=0.0,
            figure_id=figure_id,
            stroke_id=uuid4(),
            point=Point2D(x=0.5, y=0.5),
        )
    )
    assert service.figure.elements == ()


def test_shape_recognized_event_replaces_stroke_with_primitive() -> None:
    figure_id = uuid4()
    stroke_id = uuid4()
    service = FigureService(EventBus(), figure_id=figure_id)
    service.apply(
        StrokeStartEvent(
            timestamp_ms=0.0,
            figure_id=figure_id,
            stroke_id=stroke_id,
            point=Point2D(x=0.4, y=0.4),
        )
    )
    primitive = Circle(center=Point2D(x=0.5, y=0.5), radius=0.1)
    service.apply(
        ShapeRecognizedEvent(
            timestamp_ms=100.0,
            figure_id=figure_id,
            replaced_stroke_id=stroke_id,
            primitive=primitive,
        )
    )
    assert len(service.figure.elements) == 1
    assert isinstance(service.figure.elements[0], Circle)
