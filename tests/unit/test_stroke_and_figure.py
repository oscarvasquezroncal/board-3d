from __future__ import annotations

from neonboard.domain.figure import Figure
from neonboard.domain.primitives import Circle, Square
from neonboard.domain.stroke import Point2D, Stroke


def test_point2d_validates_unit_range() -> None:
    p = Point2D(x=0.5, y=0.25)
    assert p.x == 0.5
    assert p.y == 0.25


def test_stroke_with_appended_point_returns_new_instance() -> None:
    stroke = Stroke(points=(Point2D(x=0.1, y=0.1),))
    new_stroke = stroke.with_appended_point(Point2D(x=0.2, y=0.3))
    assert stroke.points == (Point2D(x=0.1, y=0.1),)
    assert new_stroke.points == (Point2D(x=0.1, y=0.1), Point2D(x=0.2, y=0.3))


def test_figure_with_added_element_appends() -> None:
    figure = Figure()
    stroke = Stroke(points=(Point2D(x=0.1, y=0.1),))
    new_figure = figure.with_added_element(stroke)
    assert new_figure.elements == (stroke,)
    assert figure.elements == ()


def test_figure_with_updated_last_stroke_replaces_last_stroke() -> None:
    s1 = Stroke(points=(Point2D(x=0.1, y=0.1),))
    s2 = Stroke(points=(Point2D(x=0.2, y=0.2),))
    figure = Figure().with_added_element(s1).with_added_element(s2)
    updated = s2.with_appended_point(Point2D(x=0.3, y=0.3))
    new_figure = figure.with_updated_last_stroke(updated)
    assert isinstance(new_figure.elements[-1], Stroke)
    assert new_figure.elements[-1].points[-1] == Point2D(x=0.3, y=0.3)
    assert new_figure.elements[0] == s1


def test_figure_with_updated_last_stroke_skips_primitives() -> None:
    stroke = Stroke(points=(Point2D(x=0.1, y=0.1),))
    circle = Circle(center=Point2D(x=0.5, y=0.5), radius=0.2)
    figure = Figure().with_added_element(stroke).with_added_element(circle)
    new_stroke = stroke.with_appended_point(Point2D(x=0.3, y=0.3))
    new_figure = figure.with_updated_last_stroke(new_stroke)
    assert isinstance(new_figure.elements[0], Stroke)
    assert new_figure.elements[0].points[-1] == Point2D(x=0.3, y=0.3)
    assert new_figure.elements[1] == circle


def test_figure_with_replaced_element_swaps_by_id() -> None:
    stroke = Stroke(points=(Point2D(x=0.1, y=0.1),))
    figure = Figure().with_added_element(stroke)
    circle = Circle(center=Point2D(x=0.5, y=0.5), radius=0.1)
    new_figure = figure.with_replaced_element(stroke.id, circle)
    assert len(new_figure.elements) == 1
    assert isinstance(new_figure.elements[0], Circle)


def test_figure_with_rotation_delta_accumulates() -> None:
    figure = Figure().with_rotation_delta(0.5).with_rotation_delta(0.25)
    assert abs(figure.rotation_y - 0.75) < 1e-9


def test_figure_with_target_scale_replaces() -> None:
    figure = Figure().with_target_scale(2.0).with_target_scale(3.5)
    assert figure.scale == 3.5


def test_figure_cleared_empties_elements_and_resets_transforms() -> None:
    figure = (
        Figure()
        .with_added_element(Stroke(points=(Point2D(x=0.1, y=0.1),)))
        .with_added_element(Circle(center=Point2D(x=0.5, y=0.5), radius=0.2))
        .with_rotation_delta(1.2)
        .with_target_scale(2.5)
    )
    cleared = figure.cleared()
    assert cleared.elements == ()
    assert cleared.rotation_y == 0.0
    assert cleared.scale == 1.0
    assert cleared.id == figure.id


def test_figure_with_mixed_elements_supports_rotation_and_scale() -> None:
    stroke = Stroke(points=(Point2D(x=0.1, y=0.1),))
    circle = Circle(center=Point2D(x=0.5, y=0.5), radius=0.2)
    square = Square(center=Point2D(x=0.7, y=0.7), side=0.1)
    figure = Figure(elements=(stroke, circle, square))
    transformed = figure.with_rotation_delta(0.6).with_target_scale(1.8)
    assert transformed.rotation_y == 0.6
    assert transformed.scale == 1.8
    assert len(transformed.elements) == 3
    assert isinstance(transformed.elements[0], Stroke)
    assert isinstance(transformed.elements[1], Circle)
    assert isinstance(transformed.elements[2], Square)
