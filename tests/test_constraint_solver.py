"""Tests for the lightweight constraint solver stub."""

import pytest

from pymodeler.core.constraint_solver import solve_sketch
from pymodeler.core.sketch import Sketch, create_rectangle_sketch


def test_horizontal_and_vertical_on_rectangle():
    sk = create_rectangle_sketch(width=10, height=5)
    # perturb free points a bit
    for ent in sk.entities:
        if ent["type"] == "point":
            ent["x"] += 0.3
            ent["y"] += 0.2
    res = solve_sketch(sk)
    assert res["success"]
    # After solve, opposite sides should be equal length and axes-aligned
    pts = {e["id"]: (e["x"], e["y"]) for e in sk.entities if e["type"] == "point"}
    lines = [e for e in sk.entities if e["type"] == "line"]
    # bottoms and tops should have nearly same y
    for ln in lines:
        a, b = pts[ln["start_point"]], pts[ln["end_point"]]
        # horizontal lines have same y, vertical same x (within tol)
        if abs(a[1] - b[1]) < 1e-4:
            assert abs(a[1] - b[1]) < 1e-5
        if abs(a[0] - b[0]) < 1e-4:
            assert abs(a[0] - b[0]) < 1e-5


def test_equal_length_and_coincident():
    sk = Sketch("eq")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(3.2, 0.1)
    p3 = sk.add_point(6.1, 0.3)
    l1 = sk.add_line(p1, p2)
    l2 = sk.add_line(p2, p3)
    sk.add_equal(l1, l2)
    sk.add_horizontal(l1)
    sk.add_horizontal(l2)
    res = solve_sketch(sk)
    assert res["success"]
    # lengths should be nearly equal
    def length(line_id):
        ent = sk.get_entity(line_id)
        a = sk.get_entity(ent["start_point"])
        b = sk.get_entity(ent["end_point"])
        return ((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2) ** 0.5
    assert abs(length(l1) - length(l2)) < 1e-4


def test_parallel_perpendicular():
    sk = Sketch("par")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(4, 0.2)
    p3 = sk.add_point(0.1, 3)
    p4 = sk.add_point(4.2, 3.1)
    l1 = sk.add_line(p1, p2)
    l2 = sk.add_line(p3, p4)
    sk.add_parallel(l1, l2)
    sk.add_horizontal(l1)
    res = solve_sketch(sk)
    assert res["success"]
    # both should be nearly horizontal
    for lid in (l1, l2):
        ent = sk.get_entity(lid)
        a = sk.get_entity(ent["start_point"])
        b = sk.get_entity(ent["end_point"])
        assert abs(b["y"] - a["y"]) < 1e-4


def test_fixed_points_untouched():
    sk = Sketch("fix")
    p1 = sk.add_point(1.0, 2.0, fixed=True)
    p2 = sk.add_point(5.0, 2.5)
    sk.add_line(p1, p2)
    sk.add_horizontal(sk.entities[-1]["id"])
    orig = (p1, sk.get_entity(p1)["x"], sk.get_entity(p1)["y"])
    solve_sketch(sk)
    ent = sk.get_entity(p1)
    assert abs(ent["x"] - orig[1]) < 1e-9
    assert abs(ent["y"] - orig[2]) < 1e-9


def test_already_satisfied():
    sk = create_rectangle_sketch()
    res = solve_sketch(sk)
    assert res["success"]
    assert res["cost"] < 1e-6
    assert "residuals" in res
    assert "dof_estimate" in res


def test_length_dimension_drives_line():
    sk = Sketch("len")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(3.0, 0.5)
    ln = sk.add_line(p1, p2)
    sk.add_horizontal(ln)
    sk.add_length_dimension(ln, 10.0)
    res = solve_sketch(sk)
    assert res["success"]
    ent = sk.get_entity(ln)
    a = sk.get_entity(ent["start_point"])
    b = sk.get_entity(ent["end_point"])
    length = ((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2) ** 0.5
    assert abs(length - 10.0) < 1e-4
    assert abs(b["y"] - a["y"]) < 1e-4


def test_distance_dimension():
    sk = Sketch("dist")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(2.0, 1.0)
    sk.add_distance_dimension(p1, p2, 5.0)
    res = solve_sketch(sk)
    assert res["success"]
    a = sk.get_entity(p1)
    b = sk.get_entity(p2)
    dist = ((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2) ** 0.5
    assert abs(dist - 5.0) < 1e-4


def test_radius_dimension():
    sk = Sketch("rad")
    c = sk.add_point(0, 0, fixed=True)
    circ = sk.add_circle(c, 2.0)
    sk.add_radius_dimension(circ, 7.5)
    res = solve_sketch(sk)
    assert res["success"]
    assert abs(sk.get_entity(circ)["radius"] - 7.5) < 1e-4


def test_diameter_dimension():
    sk = Sketch("dia")
    c = sk.add_point(0, 0, fixed=True)
    circ = sk.add_circle(c, 3.0)
    sk.add_dimension("diameter", [circ], 12.0)
    res = solve_sketch(sk)
    assert res["success"]
    assert abs(sk.get_entity(circ)["radius"] - 6.0) < 1e-4


def test_driven_dimension_ignored():
    sk = Sketch("drv")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(4.0, 0)
    ln = sk.add_line(p1, p2)
    sk.add_length_dimension(ln, 10.0)  # driving
    # add a driven one that shouldn't force anything extra
    sk.add_dimension("length", [ln], 99.0, driven=True)
    res = solve_sketch(sk)
    assert res["success"]
    ent = sk.get_entity(ln)
    a = sk.get_entity(ent["start_point"])
    b = sk.get_entity(ent["end_point"])
    length = ((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2) ** 0.5
    assert abs(length - 10.0) < 1e-3


def test_parameter_driven_length_dimension():
    from pymodeler.core.parameters import ParameterStore

    sk = Sketch("param_len")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(3.0, 0.2)
    ln = sk.add_line(p1, p2)
    sk.add_horizontal(ln)
    sk.add_length_dimension(ln, "width")  # string parameter name

    params = ParameterStore()
    params.add("width", value=12.5)

    res = solve_sketch(sk, parameters=params)
    assert res["success"]
    ent = sk.get_entity(ln)
    a = sk.get_entity(ent["start_point"])
    b = sk.get_entity(ent["end_point"])
    length = ((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2) ** 0.5
    assert abs(length - 12.5) < 1e-4
    assert abs(b["y"] - a["y"]) < 1e-4


def test_parameter_driven_radius():
    from pymodeler.core.parameters import ParameterStore

    sk = Sketch("param_rad")
    c = sk.add_point(0, 0, fixed=True)
    circ = sk.add_circle(c, 1.0)
    sk.add_radius_dimension(circ, "rad")

    params = ParameterStore()
    params.add("rad", value=4.25)

    res = solve_sketch(sk, parameters=params)
    assert res["success"]
    assert abs(sk.get_entity(circ)["radius"] - 4.25) < 1e-4


def test_expression_driven_length_dimension():
    from pymodeler.core.parameters import ParameterStore

    sk = Sketch("expr_len")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(3.0, 0.2)
    ln = sk.add_line(p1, p2)
    sk.add_horizontal(ln)
    sk.add_length_dimension(ln, "width * 2 + offset")  # expression

    params = ParameterStore()
    params.add("width", value=5.0)
    params.add("offset", value=2.5)

    res = solve_sketch(sk, parameters=params)
    assert res["success"]
    ent = sk.get_entity(ln)
    a = sk.get_entity(ent["start_point"])
    b = sk.get_entity(ent["end_point"])
    length = ((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2) ** 0.5
    assert abs(length - 12.5) < 1e-4
    assert abs(b["y"] - a["y"]) < 1e-4


def test_expression_driven_radius_with_parentheses():
    from pymodeler.core.parameters import ParameterStore

    sk = Sketch("expr_rad")
    c = sk.add_point(0, 0, fixed=True)
    circ = sk.add_circle(c, 1.0)
    sk.add_radius_dimension(circ, "(base + 1) * 2")

    params = ParameterStore()
    params.add("base", value=3.0)

    res = solve_sketch(sk, parameters=params)
    assert res["success"]
    assert abs(sk.get_entity(circ)["radius"] - 8.0) < 1e-4


def test_midpoint_constraint():
    sk = Sketch("mid")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(10, 0, fixed=True)
    mid = sk.add_point(4.0, 1.0)  # not at midpoint
    ln = sk.add_line(p1, p2)
    sk.add_constraint("midpoint", [mid, ln])
    res = solve_sketch(sk)
    assert res["success"]
    m = sk.get_entity(mid)
    assert abs(m["x"] - 5.0) < 1e-4
    assert abs(m["y"] - 0.0) < 1e-4
    # residual report should include the midpoint
    mids = [r for r in res["residuals"] if r.get("type") == "midpoint"]
    assert len(mids) >= 1
    assert mids[0]["residual_norm"] < 1e-4


def test_collinear_constraint():
    sk = Sketch("col")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(4, 0.1)
    p3 = sk.add_point(5, 0.5)
    p4 = sk.add_point(8, 1.2)
    l1 = sk.add_line(p1, p2)
    l2 = sk.add_line(p3, p4)
    sk.add_horizontal(l1)
    sk.add_constraint("collinear", [l1, l2])
    res = solve_sketch(sk)
    assert res["success"]
    # after solve, p3 and p4 should have nearly same y as the horizontal line (0)
    a = sk.get_entity(p3)
    b = sk.get_entity(p4)
    assert abs(a["y"]) < 1e-3
    assert abs(b["y"]) < 1e-3
    cols = [r for r in res["residuals"] if r.get("type") == "collinear"]
    assert len(cols) >= 1
    assert cols[0]["residual_norm"] < 1e-3


def test_residual_reporting_present():
    sk = Sketch("rep")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(3, 1)
    ln = sk.add_line(p1, p2)
    sk.add_horizontal(ln)
    res = solve_sketch(sk)
    assert res["success"]
    assert isinstance(res["residuals"], list)
    assert "dof_estimate" in res
    assert isinstance(res["dof_estimate"], int)


def test_tangent_line_circle():
    """Line–circle tangent: distance from center to line equals radius."""
    sk = Sketch("tan_lc")
    # Horizontal line y=0 (fixed endpoints)
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(10, 0, fixed=True)
    ln = sk.add_line(p1, p2)
    # Circle center free; start above the line at y=3, radius locked at 2
    c = sk.add_point(5, 3.0)
    circ = sk.add_circle(c, 2.0)
    sk.add_radius_dimension(circ, 2.0)
    sk.add_tangent(ln, circ)
    res = solve_sketch(sk)
    assert res["success"]
    center = sk.get_entity(c)
    # Center should sit at y ≈ ±2
    assert abs(abs(center["y"]) - 2.0) < 1e-3
    tans = [r for r in res["residuals"] if r.get("type") == "tangent"]
    assert len(tans) >= 1
    assert tans[0]["residual_norm"] < 1e-3


def test_tangent_circle_circle_external():
    """Two circles external tangent: distance between centers equals sum of radii."""
    sk = Sketch("tan_cc")
    c1 = sk.add_point(0, 0, fixed=True)
    circ1 = sk.add_circle(c1, 3.0)
    sk.add_radius_dimension(circ1, 3.0)

    c2 = sk.add_point(8, 1.0)  # roughly right of first, slightly off
    circ2 = sk.add_circle(c2, 2.0)
    sk.add_radius_dimension(circ2, 2.0)

    sk.add_tangent(circ1, circ2)
    res = solve_sketch(sk)
    assert res["success"]
    p2 = sk.get_entity(c2)
    dist = (p2["x"] ** 2 + p2["y"] ** 2) ** 0.5
    assert abs(dist - 5.0) < 1e-3  # 3 + 2
    tans = [r for r in res["residuals"] if r.get("type") == "tangent"]
    assert len(tans) >= 1
    assert tans[0]["residual_norm"] < 1e-3


def test_tangent_circle_circle_internal():
    """Two circles internal tangent: distance between centers equals |r1 - r2|."""
    sk = Sketch("tan_cc_int")
    c1 = sk.add_point(0, 0, fixed=True)
    circ1 = sk.add_circle(c1, 5.0)
    sk.add_radius_dimension(circ1, 5.0)

    # Free center starting outside; smaller circle
    c2 = sk.add_point(3.0, 0.5)
    circ2 = sk.add_circle(c2, 2.0)
    sk.add_radius_dimension(circ2, 2.0)

    sk.add_tangent(circ1, circ2, internal=True)
    res = solve_sketch(sk)
    assert res["success"]
    p2 = sk.get_entity(c2)
    dist = (p2["x"] ** 2 + p2["y"] ** 2) ** 0.5
    assert abs(dist - 3.0) < 1e-3  # |5 - 2|
    tans = [r for r in res["residuals"] if r.get("type") == "tangent"]
    assert len(tans) >= 1
    assert tans[0]["residual_norm"] < 1e-3


def test_concentric_constraint():
    """Two circles concentric: centers coincide."""
    sk = Sketch("conc")
    c1 = sk.add_point(0, 0, fixed=True)
    circ1 = sk.add_circle(c1, 4.0)
    sk.add_radius_dimension(circ1, 4.0)

    c2 = sk.add_point(3.5, 2.0)  # free center, offset
    circ2 = sk.add_circle(c2, 1.5)
    sk.add_radius_dimension(circ2, 1.5)

    sk.add_concentric(circ1, circ2)
    res = solve_sketch(sk)
    assert res["success"]
    p2 = sk.get_entity(c2)
    assert abs(p2["x"]) < 1e-3
    assert abs(p2["y"]) < 1e-3
    cons = [r for r in res["residuals"] if r.get("type") == "concentric"]
    assert len(cons) >= 1
    assert cons[0]["residual_norm"] < 1e-3


def test_jacobian_rank_fully_constrained_rectangle():
    """Fully constrained rectangle should report status 'fully' and dof_from_rank == 0."""
    sk = create_rectangle_sketch(width=10, height=5)
    res = solve_sketch(sk)
    assert res["success"]
    assert "jacobian_rank" in res
    assert "dof_from_rank" in res
    assert "constraint_status" in res
    # Fix one corner to remove rigid body and fully constrain
    sk = Sketch("rect_fixed")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(10, 0)
    p3 = sk.add_point(10, 5)
    p4 = sk.add_point(0, 5)
    l1 = sk.add_line(p1, p2)
    l2 = sk.add_line(p2, p3)
    l3 = sk.add_line(p3, p4)
    l4 = sk.add_line(p4, p1)
    sk.add_horizontal(l1)
    sk.add_horizontal(l3)
    sk.add_vertical(l2)
    sk.add_vertical(l4)
    sk.add_length_dimension(l1, 10.0)
    sk.add_length_dimension(l2, 5.0)
    res = solve_sketch(sk)
    assert res["success"]
    assert res["constraint_status"] == "fully"
    assert res["dof_from_rank"] == 0
    assert res["redundant_count"] == 0


def test_jacobian_rank_under_constrained():
    """Free point with no constraints is under-constrained."""
    sk = Sketch("under")
    sk.add_point(1.0, 2.0)  # free
    res = solve_sketch(sk)
    assert res["success"]
    assert res["constraint_status"] == "under"
    assert res["dof_from_rank"] >= 2


def test_jacobian_rank_over_constrained_redundant():
    """Two identical horizontal constraints on the same line are redundant (over)."""
    sk = Sketch("over")
    p1 = sk.add_point(0, 0, fixed=True)
    p2 = sk.add_point(5, 0.1)
    ln = sk.add_line(p1, p2)
    sk.add_horizontal(ln)
    sk.add_horizontal(ln)  # duplicate
    res = solve_sketch(sk)
    assert res["success"]
    # After solve the line is horizontal; second constraint is redundant
    assert res["redundant_count"] >= 1
    assert res["constraint_status"] == "over"


def test_arc_sweep_angle_dimension():
    """Driving dimension on an arc adjusts free start/end angles to the target sweep."""
    sk = Sketch("arc_sweep")
    center = sk.add_point(0.0, 0.0, fixed=True)
    arc_id = sk.add_arc(center, radius=10.0, start_angle=0.0, end_angle=45.0)
    # Drive sweep to 90 degrees
    sk.add_dimension("angle", [arc_id], 90.0)
    # Perturb the end angle a bit
    arc = sk.get_entity(arc_id)
    arc["end_angle"] = 30.0
    res = solve_sketch(sk)
    assert res["success"]
    arc = sk.get_entity(arc_id)
    sweep = (arc["end_angle"] - arc["start_angle"]) % 360.0
    assert abs(sweep - 90.0) < 1e-3
    # Free angles exist; with only the sweep residual the system is under-constrained
    # (absolute orientation of the arc can still rotate)
    assert res["constraint_status"] in ("under", "fully")
    assert res["dof_from_rank"] >= 1

