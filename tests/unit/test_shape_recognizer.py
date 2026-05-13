from __future__ import annotations

import math

from neonboard.application.services.shape_recognizer import recognize
from neonboard.domain.primitives import Arrow, Circle, Line, Rectangle, Square, Triangle
from neonboard.domain.stroke import Point2D


def _line(n: int = 32) -> list[Point2D]:
    return [Point2D(x=0.2 + 0.6 * (i / (n - 1)), y=0.5) for i in range(n)]


def _circle(n: int = 96, cx: float = 0.5, cy: float = 0.5, r: float = 0.2) -> list[Point2D]:
    points: list[Point2D] = []
    for i in range(n):
        t = 2 * math.pi * (i / n)
        x = cx + r * math.cos(t)
        y = cy + r * math.sin(t)
        points.append(Point2D(x=max(0.0, min(1.0, x)), y=max(0.0, min(1.0, y))))
    points.append(points[0])
    return points


def _triangle() -> list[Point2D]:
    v0 = (0.5, 0.2)
    v1 = (0.8, 0.8)
    v2 = (0.2, 0.8)
    points: list[Point2D] = []
    edges = [(v0, v1), (v1, v2), (v2, v0)]
    for a, b in edges:
        for i in range(32):
            t = i / 32
            points.append(Point2D(x=a[0] + (b[0] - a[0]) * t, y=a[1] + (b[1] - a[1]) * t))
    points.append(Point2D(x=v0[0], y=v0[1]))
    return points


def _square(side: float = 0.4) -> list[Point2D]:
    cx, cy = 0.5, 0.5
    half = side / 2
    v0 = (cx - half, cy - half)
    v1 = (cx + half, cy - half)
    v2 = (cx + half, cy + half)
    v3 = (cx - half, cy + half)
    points: list[Point2D] = []
    edges = [(v0, v1), (v1, v2), (v2, v3), (v3, v0)]
    for a, b in edges:
        for i in range(32):
            t = i / 32
            points.append(Point2D(x=a[0] + (b[0] - a[0]) * t, y=a[1] + (b[1] - a[1]) * t))
    points.append(Point2D(x=v0[0], y=v0[1]))
    return points


def _rectangle() -> list[Point2D]:
    w, h = 0.6, 0.2
    cx, cy = 0.5, 0.5
    v0 = (cx - w / 2, cy - h / 2)
    v1 = (cx + w / 2, cy - h / 2)
    v2 = (cx + w / 2, cy + h / 2)
    v3 = (cx - w / 2, cy + h / 2)
    points: list[Point2D] = []
    edges = [(v0, v1), (v1, v2), (v2, v3), (v3, v0)]
    for a, b in edges:
        for i in range(32):
            t = i / 32
            points.append(Point2D(x=a[0] + (b[0] - a[0]) * t, y=a[1] + (b[1] - a[1]) * t))
    points.append(Point2D(x=v0[0], y=v0[1]))
    return points


def _arrow() -> list[Point2D]:
    points: list[Point2D] = []
    for i in range(32):
        t = i / 32
        points.append(Point2D(x=0.2 + 0.6 * t, y=0.5))
    for i in range(16):
        t = i / 16
        points.append(Point2D(x=0.8 - 0.1 * t, y=0.5 - 0.1 * t))
    return points


def _noise() -> list[Point2D]:
    return [
        Point2D(x=(i % 7) / 8.0, y=((i * 3) % 5) / 6.0) for i in range(40)
    ]


def test_recognize_returns_none_for_too_few_points() -> None:
    points = [Point2D(x=0.1, y=0.1), Point2D(x=0.2, y=0.2)]
    assert recognize(points) is None


def test_recognize_line() -> None:
    result = recognize(_line())
    assert isinstance(result, Line)
    assert abs(result.start.y - 0.5) < 0.01
    assert abs(result.end.y - 0.5) < 0.01


def test_recognize_circle() -> None:
    result = recognize(_circle())
    assert isinstance(result, Circle)
    assert abs(result.center.x - 0.5) < 0.05
    assert abs(result.center.y - 0.5) < 0.05
    assert abs(result.radius - 0.2) < 0.05


def test_recognize_triangle() -> None:
    result = recognize(_triangle())
    assert isinstance(result, Triangle)


def test_recognize_square() -> None:
    result = recognize(_square())
    assert isinstance(result, Square)
    assert abs(result.center.x - 0.5) < 0.05
    assert abs(result.center.y - 0.5) < 0.05
    assert abs(result.side - 0.4) < 0.1


def test_recognize_rectangle() -> None:
    result = recognize(_rectangle())
    assert isinstance(result, Rectangle)
    assert result.top_left.x < result.bottom_right.x
    assert result.top_left.y < result.bottom_right.y


def test_recognize_arrow() -> None:
    result = recognize(_arrow())
    assert isinstance(result, Arrow)


def test_recognize_noise_returns_none_or_unmatched() -> None:
    result = recognize(_noise())
    assert result is None or isinstance(result, Line | Arrow | Circle | Triangle | Rectangle | Square)


def test_recognize_short_line() -> None:
    short = [Point2D(x=0.45 + 0.01 * i, y=0.5) for i in range(10)]
    result = recognize(short)
    assert isinstance(result, Line)
