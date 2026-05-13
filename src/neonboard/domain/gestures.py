from __future__ import annotations

from enum import Enum


class Mode(str, Enum):
    IDLE = "idle"
    DRAWING = "drawing"
    NAVIGATING = "navigating"
    ZOOMING = "zooming"


class HandPose(str, Enum):
    UNKNOWN = "unknown"
    OPEN_PALM = "open_palm"
    FIST = "fist"
    PINCH = "pinch"


__all__ = ["Mode", "HandPose"]
