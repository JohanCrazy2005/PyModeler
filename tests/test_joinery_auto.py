"""Tests for joinery auto-thickness estimation helper."""

from __future__ import annotations

from pymodeler.core.joinery import estimate_thickness_from_mesh, estimate_thickness_from_faces
from pymodeler.core.mesh import create_cube, Mesh


def test_estimate_thickness_cube():
    # 50 mm cube -> min dim 50
    cube = create_cube(size=50.0)
    assert estimate_thickness_from_mesh(cube) == 50.0


def test_estimate_thickness_panel():
    # Thin panel: 200 x 100 x 18
    verts = [
        [0, 0, 0], [200, 0, 0], [200, 100, 0], [0, 100, 0],
        [0, 0, 18], [200, 0, 18], [200, 100, 18], [0, 100, 18],
    ]
    faces = [
        [0, 1, 2, 3], [4, 5, 6, 7],
        [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
    ]
    panel = Mesh(vertices=verts, faces=faces, name="Panel")
    assert abs(estimate_thickness_from_mesh(panel) - 18.0) < 1e-6


def test_estimate_thickness_empty():
    assert estimate_thickness_from_mesh(None) == 0.0
    empty = None  # schema forbids empty meshes
    assert estimate_thickness_from_mesh(empty) == 0.0


def test_estimate_thickness_from_faces_both_sides():
    # Selecting both large faces of the panel yields the true thickness
    verts = [
        [0, 0, 0], [200, 0, 0], [200, 100, 0], [0, 100, 0],
        [0, 0, 18], [200, 0, 18], [200, 100, 18], [0, 100, 18],
    ]
    faces = [
        [0, 1, 2, 3], [4, 5, 6, 7],  # large faces
        [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
    ]
    panel = Mesh(vertices=verts, faces=faces, name="Panel")
    assert abs(estimate_thickness_from_faces(panel, [0, 1]) - 18.0) < 1e-6


def test_estimate_thickness_from_faces_single_planar_falls_back():
    # Single planar face -> min dim ~0, so fall back to whole-mesh estimate
    verts = [
        [0, 0, 0], [200, 0, 0], [200, 100, 0], [0, 100, 0],
        [0, 0, 18], [200, 0, 18], [200, 100, 18], [0, 100, 18],
    ]
    faces = [
        [0, 1, 2, 3], [4, 5, 6, 7],
        [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
    ]
    panel = Mesh(vertices=verts, faces=faces, name="Panel")
    # Face 0 is planar at z=0
    result = estimate_thickness_from_faces(panel, [0])
    assert abs(result - 18.0) < 1e-6  # fell back to whole body


def test_estimate_thickness_from_faces_none_falls_back():
    cube = create_cube(size=40.0)
    assert estimate_thickness_from_faces(cube, None) == 40.0
    assert estimate_thickness_from_faces(cube, []) == 40.0
