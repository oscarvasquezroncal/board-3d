from __future__ import annotations

from typing import Annotated, Literal, TypeAlias
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from neonboard.domain.gestures import Mode
from neonboard.domain.primitives import Primitive
from neonboard.domain.stroke import Point2D


class CursorPosition(BaseModel):
    model_config = ConfigDict(frozen=True)

    x: float
    y: float


class GestureCursorEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["cursor"] = "cursor"
    timestamp_ms: float
    cursor: CursorPosition | None = None
    pinch: bool = False


class ModeChangedEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["mode"] = "mode"
    timestamp_ms: float
    mode: Mode = Mode.IDLE


class StrokeStartEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["stroke_start"] = "stroke_start"
    timestamp_ms: float
    figure_id: UUID
    stroke_id: UUID
    point: Point2D


class StrokePointEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["stroke_point"] = "stroke_point"
    timestamp_ms: float
    figure_id: UUID
    stroke_id: UUID
    point: Point2D


class StrokeEndEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["stroke_end"] = "stroke_end"
    timestamp_ms: float
    figure_id: UUID
    stroke_id: UUID


class FigureClearEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["figure_clear"] = "figure_clear"
    timestamp_ms: float
    figure_id: UUID


class RotationDeltaEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["rotation_delta"] = "rotation_delta"
    timestamp_ms: float
    figure_id: UUID
    delta_yaw: float


class ZoomDeltaEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["zoom_delta"] = "zoom_delta"
    timestamp_ms: float
    figure_id: UUID
    target_scale: float


class HandLandmarksPayload(BaseModel):
    model_config = ConfigDict(frozen=True)

    handedness: Literal["left", "right"]
    confidence: float
    points: tuple[Point2D, ...]
    pinch_active: bool
    is_fist: bool
    is_open_palm: bool


class HandLandmarksEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["hand_landmarks"] = "hand_landmarks"
    timestamp_ms: float
    hands: tuple[HandLandmarksPayload, ...] = ()


class ShapeRecognizedEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["shape_recognized"] = "shape_recognized"
    timestamp_ms: float
    figure_id: UUID
    replaced_stroke_id: UUID
    primitive: Primitive


class FigureUpdatedEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["figure_updated"] = "figure_updated"
    timestamp_ms: float
    figure_id: UUID
    elements_count: int
    rotation_y: float
    scale: float


GestureEvent: TypeAlias = Annotated[
    GestureCursorEvent
    | ModeChangedEvent
    | StrokeStartEvent
    | StrokePointEvent
    | StrokeEndEvent
    | FigureClearEvent
    | RotationDeltaEvent
    | ZoomDeltaEvent
    | HandLandmarksEvent
    | ShapeRecognizedEvent
    | FigureUpdatedEvent,
    Field(discriminator="type"),
]


__all__ = [
    "CursorPosition",
    "GestureCursorEvent",
    "ModeChangedEvent",
    "StrokeStartEvent",
    "StrokePointEvent",
    "StrokeEndEvent",
    "FigureClearEvent",
    "RotationDeltaEvent",
    "ZoomDeltaEvent",
    "HandLandmarksPayload",
    "HandLandmarksEvent",
    "ShapeRecognizedEvent",
    "FigureUpdatedEvent",
    "GestureEvent",
]
