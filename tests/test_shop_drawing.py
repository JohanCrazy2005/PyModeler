"""Tests for shop-drawing isometric projection and section slices."""

from pymodeler.core.mesh import create_cube, Mesh
from pymodeler.core.part import Part
from pymodeler.io.shop_drawing import (
    _iso_project,
    _project_iso_edges,
    slice_mesh_with_plane,
    shop_drawing_summary,
    export_part_shop_drawing,
)


def test_iso_project_basic():
    # Origin stays near origin
    x, y = _iso_project((0, 0, 0))
    assert abs(x) < 1e-8
    assert abs(y) < 1e-8


def test_cube_iso_edges_count():
    cube = create_cube()
    lines = _project_iso_edges(cube)
    assert len(lines) == 12  # cube has 12 unique edges
    # All lines are finite
    for p1, p2 in lines:
        assert all(math.isfinite(c) for c in p1 + p2)


def test_slice_cube_midplane():
    cube = create_cube()  # typically spans [-0.5, 0.5] or [0,1]
    segs = slice_mesh_with_plane(cube)
    # A mid-plane cut of a cube should produce a closed quadrilateral (4 segments)
    assert len(segs) >= 3
    # Segments are 3D points
    for a, b in segs:
        assert len(a) == 3 and len(b) == 3


def test_shop_drawing_summary_with_part():
    part = Part(name="TestCube")
    # Minimal history that produces a cube body via a sketch-less path is hard;
    # just attach a prebuilt mesh by faking recompute result for the test.
    cube = create_cube()
    part._body = cube  # bypass recompute for unit test
    summary = shop_drawing_summary(part)
    assert summary["has_body"] is True
    assert summary["iso_edge_count"] == 12
    assert summary["section_segment_count"] >= 3
    assert "kernel" in summary["notes"].lower() or "mesh" in summary["notes"].lower()


def test_export_part_shop_drawing():
    part = Part(name="ExportTest")
    part._body = create_cube()
    data = export_part_shop_drawing(part)
    assert data["part_name"] == "ExportTest"
    assert len(data["isometric_edges"]) == 12
    assert len(data["section_segments"]) >= 3
    assert "summary" in data


import math  # used above
