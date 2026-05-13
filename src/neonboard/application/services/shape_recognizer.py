from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from neonboard.domain.primitives import (
    Arrow,
    Circle,
    Line,
    Primitive,
    Rectangle,
    Square,
    Triangle,
)
from neonboard.domain.stroke import Point2D

_RESAMPLE_COUNT = 64
_RDP_EPSILON = 0.06
_SQUARE_ASPECT_MIN = 0.85
_SQUARE_ASPECT_MAX = 1.15
_CIRCLE_RESIDUAL_MAX = 0.12
_CLOSEDNESS_THRESHOLD = 0.5
_ARROW_ANGLE_MIN_DEG = 90.0
_ARROW_ANGLE_MAX_DEG = 170.0


def recognize(points: Sequence[Point2D]) -> Primitive | None:
    if len(points) < 4:
        return None

    raw = np.array([[p.x, p.y] for p in points], dtype=np.float64)
    resampled = _resample(raw, _RESAMPLE_COUNT)
    if len(resampled) < 4:
        return None

    normalized = _normalize(resampled)
    simplified = _rdp(normalized, _RDP_EPSILON)
    if len(simplified) < 2:
        return None

    closedness = _closedness(resampled)
    bbox = _bbox(resampled)
    width = max(bbox[1, 0] - bbox[0, 0], 1e-6)
    height = max(bbox[1, 1] - bbox[0, 1], 1e-6)
    aspect_ratio = width / height
    vertex_count = len(simplified) - 1
    circle_residual = _circle_residual(resampled)

    start_pt = Point2D(x=float(raw[0, 0]), y=float(raw[0, 1]))
    end_pt = Point2D(x=float(raw[-1, 0]), y=float(raw[-1, 1]))

    if vertex_count <= 1 and closedness <= _CLOSEDNESS_THRESHOLD:
        return Line(start=start_pt, end=end_pt)

    if closedness <= _CLOSEDNESS_THRESHOLD and vertex_count == 2:
        last_angle_deg = _final_turn_degrees(simplified)
        if _ARROW_ANGLE_MIN_DEG <= last_angle_deg <= _ARROW_ANGLE_MAX_DEG:
            return Arrow(start=start_pt, end=end_pt)

    if (
        closedness > _CLOSEDNESS_THRESHOLD
        and circle_residual < _CIRCLE_RESIDUAL_MAX
        and vertex_count >= 5
    ):
        center = Point2D(
            x=float((bbox[0, 0] + bbox[1, 0]) / 2.0),
            y=float((bbox[0, 1] + bbox[1, 1]) / 2.0),
        )
        radius = float(max(width, height) / 2.0)
        return Circle(center=center, radius=radius)

    if closedness > _CLOSEDNESS_THRESHOLD and vertex_count == 3:
        return Triangle(
            v0=_to_point(simplified[0], bbox_src=bbox, normalized=True, raw_bbox=_bbox(raw)),
            v1=_to_point(simplified[1], bbox_src=bbox, normalized=True, raw_bbox=_bbox(raw)),
            v2=_to_point(simplified[2], bbox_src=bbox, normalized=True, raw_bbox=_bbox(raw)),
        )

    if closedness > _CLOSEDNESS_THRESHOLD and vertex_count == 4:
        raw_bbox = _bbox(raw)
        raw_w = max(raw_bbox[1, 0] - raw_bbox[0, 0], 1e-6)
        raw_h = max(raw_bbox[1, 1] - raw_bbox[0, 1], 1e-6)
        raw_ratio = raw_w / raw_h
        if _SQUARE_ASPECT_MIN < raw_ratio < _SQUARE_ASPECT_MAX:
            return Square(
                center=Point2D(
                    x=float((raw_bbox[0, 0] + raw_bbox[1, 0]) / 2.0),
                    y=float((raw_bbox[0, 1] + raw_bbox[1, 1]) / 2.0),
                ),
                side=float(max(raw_w, raw_h)),
            )
        return Rectangle(
            top_left=Point2D(x=float(raw_bbox[0, 0]), y=float(raw_bbox[0, 1])),
            bottom_right=Point2D(x=float(raw_bbox[1, 0]), y=float(raw_bbox[1, 1])),
        )

    return None


def _to_point(
    point: NDArray[np.float64],
    bbox_src: NDArray[np.float64],
    normalized: bool,
    raw_bbox: NDArray[np.float64],
) -> Point2D:
    if not normalized:
        return Point2D(x=float(point[0]), y=float(point[1]))
    nx_min, ny_min = bbox_src[0, 0], bbox_src[0, 1]
    nx_max, ny_max = bbox_src[1, 0], bbox_src[1, 1]
    span_x = max(nx_max - nx_min, 1e-9)
    span_y = max(ny_max - ny_min, 1e-9)
    u = (point[0] - nx_min) / span_x
    v = (point[1] - ny_min) / span_y
    x = raw_bbox[0, 0] + u * (raw_bbox[1, 0] - raw_bbox[0, 0])
    y = raw_bbox[0, 1] + v * (raw_bbox[1, 1] - raw_bbox[0, 1])
    return Point2D(x=float(np.clip(x, 0.0, 1.0)), y=float(np.clip(y, 0.0, 1.0)))


def _resample(points: NDArray[np.float64], count: int) -> NDArray[np.float64]:
    if len(points) < 2:
        return points.copy()
    segments = np.diff(points, axis=0)
    seg_lengths = np.linalg.norm(segments, axis=1)
    total = float(seg_lengths.sum())
    if total <= 1e-9:
        return np.tile(points[0], (count, 1))
    cumulative = np.concatenate([[0.0], np.cumsum(seg_lengths)])
    targets = np.linspace(0.0, total, count)
    indices = np.searchsorted(cumulative, targets, side="right") - 1
    indices = np.clip(indices, 0, len(points) - 2)
    seg_start = cumulative[indices]
    seg_lens = np.where(seg_lengths[indices] > 1e-9, seg_lengths[indices], 1.0)
    t = (targets - seg_start) / seg_lens
    t = np.clip(t, 0.0, 1.0)
    p0 = points[indices]
    p1 = points[indices + 1]
    return p0 + (p1 - p0) * t[:, None]


def _normalize(points: NDArray[np.float64]) -> NDArray[np.float64]:
    centroid = points.mean(axis=0)
    centered = points - centroid
    bbox = _bbox(centered)
    longest = max(
        bbox[1, 0] - bbox[0, 0],
        bbox[1, 1] - bbox[0, 1],
        1e-9,
    )
    return centered / longest


def _bbox(points: NDArray[np.float64]) -> NDArray[np.float64]:
    mins = points.min(axis=0)
    maxs = points.max(axis=0)
    return np.array([mins, maxs], dtype=np.float64)


def _closedness(points: NDArray[np.float64]) -> float:
    bbox = _bbox(points)
    diag = math.hypot(bbox[1, 0] - bbox[0, 0], bbox[1, 1] - bbox[0, 1])
    if diag < 1e-9:
        return 0.0
    dx = points[0, 0] - points[-1, 0]
    dy = points[0, 1] - points[-1, 1]
    return float(math.hypot(dx, dy) / diag)


def _circle_residual(points: NDArray[np.float64]) -> float:
    centroid = points.mean(axis=0)
    distances = np.linalg.norm(points - centroid, axis=1)
    mean_d = float(distances.mean())
    if mean_d < 1e-9:
        return float("inf")
    return float(distances.std() / mean_d)


def _final_turn_degrees(points: NDArray[np.float64]) -> float:
    if len(points) < 3:
        return 0.0
    a = points[-3]
    b = points[-2]
    c = points[-1]
    v1 = b - a
    v2 = c - b
    n1 = float(np.linalg.norm(v1))
    n2 = float(np.linalg.norm(v2))
    if n1 < 1e-9 or n2 < 1e-9:
        return 0.0
    cos_theta = float(np.dot(v1, v2) / (n1 * n2))
    cos_theta = max(-1.0, min(1.0, cos_theta))
    inner_rad = math.acos(cos_theta)
    turn_deg = 180.0 - math.degrees(inner_rad)
    return abs(turn_deg)


def _rdp(points: NDArray[np.float64], epsilon: float) -> NDArray[np.float64]:
    n = len(points)
    if n < 3:
        return points.copy()
    keep = [False] * n
    keep[0] = True
    keep[n - 1] = True
    _rdp_inner(points, 0, n - 1, epsilon, keep)
    return points[[i for i, k in enumerate(keep) if k]]


def _rdp_inner(
    points: NDArray[np.float64],
    start: int,
    end: int,
    epsilon: float,
    keep: list[bool],
) -> None:
    if end <= start + 1:
        return
    a = points[start]
    b = points[end]
    max_d = 0.0
    max_i = start + 1
    for i in range(start + 1, end):
        d = _point_to_segment_distance(points[i], a, b)
        if d > max_d:
            max_d = d
            max_i = i
    if max_d > epsilon:
        keep[max_i] = True
        _rdp_inner(points, start, max_i, epsilon, keep)
        _rdp_inner(points, max_i, end, epsilon, keep)


def _point_to_segment_distance(
    point: NDArray[np.float64],
    seg_a: NDArray[np.float64],
    seg_b: NDArray[np.float64],
) -> float:
    seg = seg_b - seg_a
    seg_len_sq = float(np.dot(seg, seg))
    if seg_len_sq < 1e-12:
        return float(np.linalg.norm(point - seg_a))
    t = float(np.dot(point - seg_a, seg) / seg_len_sq)
    t = max(0.0, min(1.0, t))
    projection = seg_a + t * seg
    return float(np.linalg.norm(point - projection))


__all__ = ["recognize"]
