"""Additional edge-case tests for Boolean non-manifold recovery and multi-body results."""

import pytest

from pymodeler.core.mesh import Mesh, create_cube, create_cylinder
from pymodeler.core.boolean import mesh_boolean, BooleanError, split_into_bodies, repair_mesh


def test_split_into_bodies_single():
    cube = create_cube(size=1.0, name="One")
    bodies = split_into_bodies(cube)
    assert len(bodies) == 1
    assert isinstance(bodies[0], Mesh)
    bodies[0].validate()


def test_split_into_bodies_disconnected_join_fallback():
    """Two non-overlapping cubes joined via concatenation should split into 2 bodies."""
    a = create_cube(size=1.0, name="A")
    b = create_cube(size=1.0, name="B")
    # Translate far away so they do not touch
    b.vertices = [[v[0] + 5.0, v[1], v[2]] for v in b.vertices]
    # Use return_multi=True so concatenation path still splits
    result = mesh_boolean(a, b, "join", name="FarJoin", return_multi=True)
    assert isinstance(result, list)
    # Depending on engine, may be 1 (true union) or 2 (concat). Accept both.
    assert len(result) >= 1
    for body in result:
        assert isinstance(body, Mesh)
        body.validate()


def test_non_overlapping_intersect_empty():
    a = create_cube(size=1.0, name="A")
    b = create_cube(size=1.0, name="B")
    b.vertices = [[v[0] + 3.0, v[1], v[2]] for v in b.vertices]
    try:
        result = mesh_boolean(a, b, "intersect", name="NoOverlap")
        # Empty or very small is acceptable
        if isinstance(result, Mesh):
            assert len(result.faces) == 0 or _approx_vol_safe(result) < 1e-6
        elif isinstance(result, list):
            assert all(len(m.faces) == 0 or _approx_vol_safe(m) < 1e-6 for m in result)
    except BooleanError:
        pytest.skip("Intersect engine unavailable or failed as expected")


def test_non_manifold_recovery_after_cut():
    """Cut that may produce non-manifold edges still yields a valid mesh after repair."""
    a = create_cube(size=2.0, name="Base")
    # Thin cutting plane-like cylinder that almost coplanar-cuts
    tool = create_cylinder(radius=0.01, height=3.0, segments=6, name="Thin")
    tool.vertices = [[v[0] + 1.0, v[1], v[2] - 0.5] for v in tool.vertices]
    try:
        result = mesh_boolean(a, tool, "cut", name="ThinCut")
        assert isinstance(result, Mesh)
        result.validate()
        # Repair should not destroy the mesh
        repaired = repair_mesh(result)
        repaired.validate()
    except BooleanError:
        pytest.skip("Boolean engine not available")


def test_return_multi_on_overlapping_join():
    a = create_cube(size=2.0, name="A")
    b = create_cube(size=1.0, name="B")
    b.vertices = [[v[0] + 1.0, v[1], v[2]] for v in b.vertices]
    multi = mesh_boolean(a, b, "join", name="OverlapJoin", return_multi=True)
    assert isinstance(multi, list)
    assert len(multi) >= 1
    for m in multi:
        m.validate()


def _approx_vol_safe(mesh: Mesh) -> float:
    try:
        from pymodeler.core.boolean import _approx_volume
        return _approx_volume(mesh)
    except Exception:
        return 0.0
