"""Tests for the lightweight 2D constraint solver."""

import math

import pytest

from pymodeler.core import Sketch, create_rectangle_sketch


def test_tangent_line_circle():
    sk = Sketch("tangent")
    # Horizontal line on x-axis
    p1 = sk.add_point(0.0, 0.0, fixed=True)
    p2 = sk.add_point(10.0, 0.0, fixed=True)
    line = sk.add_line(p1, p2)
    # Circle whose center should end up at y = radius
    c = sk.add_point(5.0, 3.0)
    circ = sk.add_circle(c, 2.0)
    sk.add_tangent(line, circ)
    sk.add_radius_dimension(circ, 2.0)

    result = sk.solve()
    assert result["success"]
    center = sk.get_entity(c)
    # Distance from center to line (y=0) should equal radius 2
    assert abs(abs(center["y"]) - 2.0) < 1e-3


def test_equal_distance():
    sk = Sketch("eqdist")
    a = sk.add_point(0.0, 0.0, fixed=True)
    b = sk.add_point(4.0, 0.0)
    c = sk.add_point(0.0, 1.0, fixed=True)
    d = sk.add_point(1.0, 1.0)
    sk.add_equal_distance(a, b, c, d)
    line_ab = sk.add_line(a, b)
    sk.add_horizontal(line_ab)
    sk.add_length_dimension(line_ab, 5.0)
    # Make second pair horizontal too for simplicity
    line_cd = sk.add_line(c, d)
    sk.add_horizontal(line_cd)

    result = sk.solve()
    assert result["success"]
    db = sk.get_entity(b)
    dd = sk.get_entity(d)
    assert abs(db["x"] - 5.0) < 1e-3
    assert abs(dd["x"] - 5.0) < 1e-3


def test_angle_dimension():
    sk = Sketch("angle")
    # Two lines from origin
    o = sk.add_point(0.0, 0.0, fixed=True)
    p1 = sk.add_point(3.0, 0.0, fixed=True)
    p2 = sk.add_point(1.0, 1.0)
    l1 = sk.add_line(o, p1)
    l2 = sk.add_line(o, p2)
    sk.add_dimension("angle", 45.0, [l1, l2])
    sk.add_length_dimension(l2, 4.0)

    result = sk.solve()
    assert result["success"]
    # After solve, the angle should be 45 degrees
    e2 = sk.get_entity(p2)
    ang = abs(math.degrees(math.atan2(e2["y"], e2["x"])))
    assert abs(ang - 45.0) < 2.0  # loose tolerance for least-squares


# Keep existing tests below
def test_horizontal_and_length_dimension():
    sk = Sketch("test")
    p1 = sk.add_point(0.0, 0.0, fixed=True)
    p2 = sk.add_point(3.0, 1.5)  # not horizontal, wrong length
    line = sk.add_line(p1, p2)
    sk.add_horizontal(line)
    sk.add_length_dimension(line, 5.0)

    result = sk.solve()
    assert result["success"]
    assert result["residual_norm"] < 1e-5

    # End point should now be at (5, 0)
    end = sk.get_entity(p2)
    assert abs(end["x"] - 5.0) < 1e-4
    assert abs(end["y"] - 0.0) < 1e-4


def test_vertical_constraint():
    sk = Sketch()
    p1 = sk.add_point(1.0, 0.0, fixed=True)
    p2 = sk.add_point(2.0, 3.0)
    line = sk.add_line(p1, p2)
    sk.add_vertical(line)

    result = sk.solve()
    assert result["success"]
    end = sk.get_entity(p2)
    assert abs(end["x"] - 1.0) < 1e-4


def test_coincident_points():
    sk = Sketch()
    a = sk.add_point(0.0, 0.0, fixed=True)
    b = sk.add_point(4.0, 3.0)
    sk.add_coincident(a, b)

    result = sk.solve()
    assert result["success"]
    b_ent = sk.get_entity(b)
    assert abs(b_ent["x"]) < 1e-4
    assert abs(b_ent["y"]) < 1e-4


def test_parallel_and_perpendicular():
    sk = Sketch()
    # Base line horizontal
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(4, 0, fixed=True)
    base = sk.add_line(p1, p2)

    # Second line should become parallel
    p3 = sk.add_point(0, 2)
    p4 = sk.add_point(3, 3)
    other = sk.add_line(p3, p4)
    sk.add_parallel(base, other)

    result = sk.solve()
    assert result["success"]
    # After solve, dy of other should be ~0
    e3 = sk.get_entity(p3)
    e4 = sk.get_entity(p4)
    assert abs(e4["y"] - e3["y"]) < 1e-4


def test_equal_length():
    sk = Sketch()
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(5, 0)
    l1 = sk.add_line(p1, p2)
    sk.add_horizontal(l1)
    sk.add_length_dimension(l1, 4.0)

    p3 = sk.add_point(0, 1, fixed=True)
    p4 = sk.add_point(1, 1)
    l2 = sk.add_line(p3, p4)
    sk.add_horizontal(l2)
    sk.add_equal(l1, l2)

    result = sk.solve()
    assert result["success"]
    e4 = sk.get_entity(p4)
    # length should be 4
    assert abs(e4["x"] - 4.0) < 1e-3


def test_circle_radius_dimension():
    sk = Sketch()
    c = sk.add_point(0, 0, fixed=True)
    circ = sk.add_circle(c, 1.0)
    sk.add_radius_dimension(circ, 2.5)

    result = sk.solve()
    assert result["success"]
    assert abs(sk.get_entity(circ)["radius"] - 2.5) < 1e-4


def test_rectangle_with_dimensions():
    sk = create_rectangle_sketch(width=10, height=5)
    # Add horizontal/vertical and dimensions
    lines = [e for e in sk.entities if e["type"] == "line"]
    # Assume order: bottom, right, top, left
    sk.add_horizontal(lines[0]["id"])
    sk.add_horizontal(lines[2]["id"])
    sk.add_vertical(lines[1]["id"])
    sk.add_vertical(lines[3]["id"])
    sk.add_length_dimension(lines[0]["id"], 8.0)
    sk.add_length_dimension(lines[1]["id"], 4.0)

    result = sk.solve()
    assert result["success"]
    assert result["residual_norm"] < 1e-4


def test_empty_and_fixed():
    sk = Sketch()
    result = sk.solve()
    assert result["success"]

    sk.add_point(1, 2, fixed=True)
    result = sk.solve()
    assert result["success"]
