from __future__ import annotations

from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class Point2D(BaseModel):
    model_config = ConfigDict(frozen=True)

    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)


class Stroke(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    points: tuple[Point2D, ...] = ()
    created_at_ms: float = 0.0

    def with_appended_point(self, point: Point2D) -> Stroke:
        return self.model_copy(update={"points": (*self.points, point)})


__all__ = ["Point2D", "Stroke"]
