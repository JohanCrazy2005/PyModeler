"""Tests for Mesh AABB and thickness estimation."""

import pytest

from pymodeler.core.mesh import Mesh, create_cube, create_cylinder
from pymodeler.core.part import Part


def test_cube_aabb():
    cube = create_cube(size=2.0)
    mins, maxs = cube.get_aabb()
    assert mins == pytest.approx([-1.0, -1.0, -1.0])
    assert maxs == pytest.approx([1.0, 1.0, 1.0])
    sizes = cube.get_aabb_size()
    assert sizes == pytest.approx([2.0, 2.0, 2.0])
    assert cube.get_thickness_estimate() == pytest.approx(2.0)
    assert cube.get_thickness_estimate("z") == pytest.approx(2.0)


def test_thin_plate_thickness():
    # Thin plate in XY, thickness in Z
    verts = [
        [-10, -5, -0.9],
        [10, -5, -0.9],
        [10, 5, -0.9],
        [-10, 5, -0.9],
        [-10, -5, 0.9],
        [10, -5, 0.9],
        [10, 5, 0.9],
        [-10, 5, 0.9],
    ]
    faces = [[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6]]
    plate = Mesh(vertices=verts, faces=faces, name="Plate")
    mins, maxs = plate.get_aabb()
    assert mins[2] == pytest.approx(-0.9)
    assert maxs[2] == pytest.approx(0.9)
    assert plate.get_thickness_estimate() == pytest.approx(1.8)
    assert plate.get_thickness_estimate("z") == pytest.approx(1.8)
    assert plate.get_thickness_estimate("x") == pytest.approx(20.0)


def test_part_body_aabb():
    # Simple part that produces a cube via extrude would be heavy; use direct mesh body
    part = Part(name="TestPart")
    # Force a body by assigning after recompute path is hard; just test the helpers with None
    assert part.get_body_aabb() is None
    assert part.get_body_thickness_estimate() is None

    # Manually set body for test
    cube = create_cube(4.0)
    part._body = cube
    aabb = part.get_body_aabb()
    assert aabb is not None
    mins, maxs = aabb
    assert mins == pytest.approx([-2.0, -2.0, -2.0])
    assert part.get_body_thickness_estimate() == pytest.approx(4.0)
