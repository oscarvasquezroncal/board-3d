from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Handedness(str, Enum):
    LEFT = "left"
    RIGHT = "right"


class Landmark(BaseModel):
    model_config = ConfigDict(frozen=True)

    x: float
    y: float
    z: float


class Hand(BaseModel):
    model_config = ConfigDict(frozen=True)

    handedness: Handedness
    confidence: float = Field(ge=0.0, le=1.0)
    landmarks: tuple[Landmark, ...]


__all__ = ["Handedness", "Landmark", "Hand"]
