from __future__ import annotations

from typing import Annotated, Literal, TypeAlias
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from neonboard.domain.stroke import Point2D


class Line(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["line"] = "line"
    id: UUID = Field(default_factory=uuid4)
    start: Point2D
    end: Point2D


class Arrow(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["arrow"] = "arrow"
    id: UUID = Field(default_factory=uuid4)
    start: Point2D
    end: Point2D


class Circle(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["circle"] = "circle"
    id: UUID = Field(default_factory=uuid4)
    center: Point2D
    radius: float = Field(gt=0.0)


class Triangle(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["triangle"] = "triangle"
    id: UUID = Field(default_factory=uuid4)
    v0: Point2D
    v1: Point2D
    v2: Point2D


class Rectangle(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["rectangle"] = "rectangle"
    id: UUID = Field(default_factory=uuid4)
    top_left: Point2D
    bottom_right: Point2D


class Square(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["square"] = "square"
    id: UUID = Field(default_factory=uuid4)
    center: Point2D
    side: float = Field(gt=0.0)


Primitive: TypeAlias = Annotated[
    Line | Arrow | Circle | Triangle | Rectangle | Square,
    Field(discriminator="type"),
]


__all__ = [
    "Line",
    "Arrow",
    "Circle",
    "Triangle",
    "Rectangle",
    "Square",
    "Primitive",
]
