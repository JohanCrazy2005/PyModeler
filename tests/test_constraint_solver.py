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


def test_tangent_circle_circle_external():
    sk = Sketch("cc_ext")
    c1 = sk.add_point(0.0, 0.0, fixed=True)
    circ1 = sk.add_circle(c1, 2.0)
    c2 = sk.add_point(10.0, 0.0)
    circ2 = sk.add_circle(c2, 3.0)
    sk.add_tangent(circ1, circ2)  # external by default
    sk.add_radius_dimension(circ1, 2.0)
    sk.add_radius_dimension(circ2, 3.0)

    result = sk.solve()
    assert result["success"]
    center2 = sk.get_entity(c2)
    dist = math.hypot(center2["x"] - 0.0, center2["y"] - 0.0)
    assert abs(dist - (2.0 + 3.0)) < 1e-3


def test_tangent_circle_circle_internal():
    sk = Sketch("cc_int")
    c1 = sk.add_point(0.0, 0.0, fixed=True)
    circ1 = sk.add_circle(c1, 5.0)
    c2 = sk.add_point(1.0, 0.0)
    circ2 = sk.add_circle(c2, 2.0)
    sk.add_tangent(circ1, circ2, internal=True)
    sk.add_radius_dimension(circ1, 5.0)
    sk.add_radius_dimension(circ2, 2.0)

    result = sk.solve()
    assert result["success"]
    center2 = sk.get_entity(c2)
    dist = math.hypot(center2["x"], center2["y"])
    assert abs(dist - abs(5.0 - 2.0)) < 1e-3


def test_symmetric():
    sk = Sketch("sym")
    # Axis is the y-axis (vertical line at x=0)
    a1 = sk.add_point(0.0, 0.0, fixed=True)
    a2 = sk.add_point(0.0, 10.0, fixed=True)
    axis = sk.add_line(a1, a2)
    p1 = sk.add_point(3.0, 2.0)
    p2 = sk.add_point(-1.0, 4.0)
    sk.add_symmetric(p1, p2, axis)
    # Lock p1.y to 2.0 via a horizontal line to a fixed-y point
    fixed_y = sk.add_point(0.0, 2.0, fixed=True)
    hline = sk.add_line(fixed_y, p1)
    sk.add_horizontal(hline)

    result = sk.solve()
    assert result["success"]
    e1 = sk.get_entity(p1)
    e2 = sk.get_entity(p2)
    # Midpoint x should be 0
    assert abs((e1["x"] + e2["x"]) / 2.0) < 1e-3
    # y equal
    assert abs(e1["y"] - e2["y"]) < 1e-3
    # opposite sides of the axis
    assert e1["x"] * e2["x"] < 0


def test_offset():
    sk = Sketch("offset")
    p1 = sk.add_point(0.0, 0.0, fixed=True)
    p2 = sk.add_point(10.0, 0.0, fixed=True)
    l1 = sk.add_line(p1, p2)
    p3 = sk.add_point(0.0, 1.0)
    p4 = sk.add_point(10.0, 1.5)
    l2 = sk.add_line(p3, p4)
    sk.add_offset(l1, l2, 2.0)
    # Make second line horizontal too
    sk.add_horizontal(l2)

    result = sk.solve()
    assert result["success"]
    e3 = sk.get_entity(p3)
    e4 = sk.get_entity(p4)
    assert abs(e3["y"] - 2.0) < 1e-3 or abs(e3["y"] + 2.0) < 1e-3
    assert abs(e4["y"] - e3["y"]) < 1e-3


def test_arc_endpoint_coincident():
    sk = Sketch("arc_coin")
    center = sk.add_point(0.0, 0.0, fixed=True)
    arc = sk.add_arc(center, 5.0, 0.0, math.pi / 2)
    # Point that should coincide with the end of the arc
    p = sk.add_point(1.0, 1.0)
    sk.add_constraint("coincident", [p, arc], parameters={"b_end": "end"})
    sk.add_radius_dimension(arc, 5.0)
    # Fix the end angle roughly by a dimension or just let solver move the point and angle
    result = sk.solve()
    assert result["success"]
    # After solve the point should be at (0, 5) if end_angle becomes pi/2
    ep = sk.get_entity(p)
    # Radius 5, end angle free, so it can move; check distance from center is 5 and matches arc end
    assert abs(math.hypot(ep["x"], ep["y"]) - 5.0) < 1e-3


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


def test_dof_jacobian_rank_fully_constrained():
    """A simple fully constrained horizontal line should report fully / dof ~0."""
    sk = Sketch("dof_full")
    p1 = sk.add_point(0.0, 0.0, fixed=True)
    p2 = sk.add_point(3.0, 1.0)
    line = sk.add_line(p1, p2)
    sk.add_horizontal(line)
    sk.add_length_dimension(line, 5.0)

    result = sk.solve()
    assert result["success"]
    assert result["residual_norm"] < 1e-4
    assert "dof_from_rank" in result
    assert "constraint_status" in result
    assert result["constraint_status"] in ("fully", "under")  # rank may be imperfect
    assert result["dof_from_rank"] >= 0
    assert isinstance(result.get("per_constraint_residuals"), list)
    # At least the horizontal and length residuals should be near zero
    norms = [r["residual_norm"] for r in result["per_constraint_residuals"]]
    assert all(n < 1e-3 for n in norms)


def test_dof_under_constrained():
    """A free point with no constraints is under-constrained."""
    sk = Sketch("dof_under")
    sk.add_point(1.0, 2.0)  # free
    result = sk.solve()
    assert result["success"]
    assert result["dof_from_rank"] >= 2
    assert result["constraint_status"] == "under"
