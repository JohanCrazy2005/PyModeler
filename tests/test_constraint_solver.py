import unittest

"""Tests for the lightweight constraint solver."""

import math
from pymodeler.core.sketch import Sketch
from pymodeler.core.constraint_solver import solve_sketch


def test_horizontal_vertical_rectangle():
    sk = Sketch("rect")
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(10, 1)  # not yet horizontal
    p3 = sk.add_point(11, 5)
    p4 = sk.add_point(1, 4)
    bottom = sk.add_line(p1, p2)
    right = sk.add_line(p2, p3)
    top = sk.add_line(p3, p4)
    left = sk.add_line(p4, p1)
    sk.add_horizontal(bottom)
    sk.add_horizontal(top)
    sk.add_vertical(left)
    sk.add_vertical(right)
    sk.add_length_dimension(bottom, 10)
    sk.add_length_dimension(left, 5)
    res = solve_sketch(sk, max_nfev=100)
    assert res["success"]
    # After solve, bottom should be horizontal
    b = sk.get_entity(bottom)
    a = sk.get_entity(b["start_point"])
    c = sk.get_entity(b["end_point"])
    assert abs(a["y"] - c["y"]) < 1e-4
    assert abs(math.hypot(c["x"] - a["x"], c["y"] - a["y"]) - 10) < 1e-3


def test_coincident_points():
    sk = Sketch()
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(3, 4)
    sk.add_coincident(p1, p2)
    res = solve_sketch(sk)
    assert res["success"]
    e1 = sk.get_entity(p1)
    e2 = sk.get_entity(p2)
    assert abs(e1["x"] - e2["x"]) < 1e-5
    assert abs(e1["y"] - e2["y"]) < 1e-5


def test_arc_endpoint_coincidence():
    sk = Sketch()
    center = sk.add_point(0, 0, fixed=True)
    arc = sk.add_arc(center, 5.0, 0.0, 90.0)
    target = sk.add_point(5.0, 1.0)  # should move to arc start
    # constrain point to arc start
    sk.add_constraint("coincident", [target, arc], parameters={"endpoint": "start"})
    # keep radius and start angle driven so the intended configuration is unique
    sk.add_radius_dimension(arc, 5.0)
    res = solve_sketch(sk, max_nfev=150)
    assert res["success"] or res["residual_norm"] < 1e-3
    pt = sk.get_entity(target)
    # arc start at angle 0 should be (5, 0)
    assert abs(pt["x"] - 5.0) < 0.1
    assert abs(pt["y"] - 0.0) < 0.1


def test_tangent_line_circle():
    sk = Sketch()
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(10, 0, fixed=True)
    line = sk.add_line(p1, p2)
    c = sk.add_point(5, 3)
    circ = sk.add_circle(c, 2.0)
    sk.add_tangent(line, circ)
    sk.add_radius_dimension(circ, 2.0)
    res = solve_sketch(sk, max_nfev=100)
    # center should move so distance to line (y=0) equals radius
    center = sk.get_entity(c)
    assert abs(abs(center["y"]) - 2.0) < 0.05


def test_jacobian_status_and_redundant():
    sk = Sketch()
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(5, 0)
    line = sk.add_line(p1, p2)
    sk.add_horizontal(line)
    # duplicate horizontal is redundant
    sk.add_horizontal(line)
    # another duplicate
    sk.add_horizontal(line)
    res = solve_sketch(sk)
    assert "rank" in res
    assert "dof" in res
    assert "status" in res
    # at least the duplicates should be flagged as candidate redundant
    assert isinstance(res["redundant"], list)
    assert len(res["redundant"]) >= 2  # duplicates flagged by greedy independent-set


def test_concentric():
    sk = Sketch()
    c1 = sk.add_point(0, 0)
    c2 = sk.add_point(3, 4)
    sk.add_circle(c1, 2)
    sk.add_circle(c2, 3)
    sk.add_concentric(sk.entities[-2]["id"], sk.entities[-1]["id"])
    res = solve_sketch(sk)
    assert res["success"] or res["residual_norm"] < 1e-3
    a = sk.get_entity(c1)
    b = sk.get_entity(c2)
    assert abs(a["x"] - b["x"]) < 0.05
    assert abs(a["y"] - b["y"]) < 0.05


def test_equal_radius():
    sk = Sketch()
    c1 = sk.add_point(0, 0, fixed=True)
    c2 = sk.add_point(10, 0, fixed=True)
    cir1 = sk.add_circle(c1, 2.0)
    cir2 = sk.add_circle(c2, 5.0)
    sk.add_equal_radius(cir1, cir2)
    res = solve_sketch(sk, max_nfev=50)
    assert res["success"] or res["residual_norm"] < 1e-3
    r1 = sk.get_entity(cir1)["radius"]
    r2 = sk.get_entity(cir2)["radius"]
    assert abs(r1 - r2) < 1e-4


def test_symmetric():
    sk = Sketch()
    # vertical axis along x=0
    p_axis1 = sk.add_point(0, -5, fixed=True)
    p_axis2 = sk.add_point(0, 5, fixed=True)
    axis = sk.add_line(p_axis1, p_axis2)
    # two free points that should become mirrors
    a = sk.add_point(3.0, 1.0)
    b = sk.add_point(1.0, 2.0)  # not yet symmetric
    sk.add_symmetric(a, b, axis)
    # pin one coordinate so the solution is unique (midpoint y free otherwise)
    sk.add_dimension("ordinate", 1.0, [a], driven=False)
    res = solve_sketch(sk, max_nfev=80)
    assert res["success"] or res["residual_norm"] < 1e-3
    ea = sk.get_entity(a)
    eb = sk.get_entity(b)
    # reflections across x=0: same y, opposite x
    assert abs(ea["y"] - eb["y"]) < 0.05
    assert abs(ea["x"] + eb["x"]) < 0.05
    # midpoint on axis
    assert abs((ea["x"] + eb["x"]) / 2.0) < 0.05


def test_equal_distance():
    sk = Sketch()
    # Fixed base points
    a = sk.add_point(0, 0, fixed=True)
    b = sk.add_point(10, 0, fixed=True)
    c = sk.add_point(0, 5, fixed=True)
    d = sk.add_point(4, 5)  # free; should move so dist(c,d) == dist(a,b)=10
    sk.add_equal_distance(a, b, c, d)
    res = solve_sketch(sk, max_nfev=60)
    assert res["success"] or res["residual_norm"] < 1e-3
    ed = sk.get_entity(d)
    dist_cd = math.hypot(ed["x"] - 0, ed["y"] - 5)
    assert abs(dist_cd - 10.0) < 0.05


def test_offset():
    sk = Sketch()
    # Horizontal base line
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(10, 0, fixed=True)
    line1 = sk.add_line(p1, p2)
    # Second line roughly parallel but wrong distance
    p3 = sk.add_point(0, 3)
    p4 = sk.add_point(10, 3.5)
    line2 = sk.add_line(p3, p4)
    sk.add_offset(line1, line2, 5.0)
    # Drive length of second line so it stays finite
    sk.add_length_dimension(line2, 10)
    res = solve_sketch(sk, max_nfev=80)
    assert res["success"] or res["residual_norm"] < 0.1
    # Check approximate separation
    e3 = sk.get_entity(p3)
    assert abs(abs(e3["y"]) - 5.0) < 0.2


class TestConstraintSolver(unittest.TestCase):
    def test_horizontal_vertical_rectangle(self):
        test_horizontal_vertical_rectangle()

    def test_coincident_points(self):
        test_coincident_points()

    def test_arc_endpoint_coincidence(self):
        test_arc_endpoint_coincidence()

    def test_tangent_line_circle(self):
        test_tangent_line_circle()

    def test_jacobian_status_and_redundant(self):
        test_jacobian_status_and_redundant()

    def test_concentric(self):
        test_concentric()

    def test_equal_radius(self):
        test_equal_radius()

    def test_symmetric(self):
        test_symmetric()

    def test_equal_distance(self):
        test_equal_distance()

    def test_offset(self):
        test_offset()


if __name__ == "__main__":
    unittest.main()
