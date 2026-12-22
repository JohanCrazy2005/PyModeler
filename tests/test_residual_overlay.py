"""Tests for residual overlay helpers (UI wiring is smoke-tested via import when Qt available)."""

from pymodeler.core.toolpath import compute_residual_mesh, compute_rest_residuals
from pymodeler.render.viewport import ViewportWidget


def test_residual_mesh_for_overlay():
    res = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    assert res["mesh"] is not None
    assert res["method"] == "pure_prisms"
    assert len(res["mesh"].vertices) == 32  # 4 boxes * 8
    assert res["volume_estimate"] > 0
    res["mesh"].validate()


def test_no_residual_mesh():
    res = compute_residual_mesh(40.0, 20.0, 3.0, 6.0, 6.0)
    assert res["mesh"] is None
    assert res["residual_area"] == 0.0


def test_viewport_residual_overlay_material():
    """Viewport stores residual mesh with semi-transparent material (headless-safe)."""
    vp = ViewportWidget()
    assert vp.residual_overlays == []

    res = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    mesh = res["mesh"]
    assert mesh is not None

    vp.set_residual_overlay(mesh, color=(1.0, 0.2, 0.2), alpha=0.35, name="TestResidual")
    # Wire material so full draw path also consumes it
    vp.set_object_material("TestResidual", color=(1.0, 0.2, 0.2), alpha=0.35, name="Residual")
    state = vp.get_residual_overlay_state()
    assert len(state) == 1
    assert state[0]["name"] == "TestResidual"
    assert state[0]["alpha"] == 0.35
    assert abs(state[0]["color"][0] - 1.0) < 1e-6
    assert abs(state[0]["color"][1] - 0.2) < 1e-6
    assert state[0]["vertex_count"] == len(mesh.vertices)
    assert state[0]["face_count"] == len(mesh.faces)
    mat = vp.get_object_material("TestResidual")
    assert mat is not None
    assert mat["alpha"] == 0.35
    assert abs(mat["color"][0] - 1.0) < 1e-6

    # Alpha is clamped
    vp.set_residual_overlay(mesh, alpha=1.5)
    assert vp.get_residual_overlay_state()[0]["alpha"] == 1.0
    vp.set_residual_overlay(mesh, alpha=-0.2)
    assert vp.get_residual_overlay_state()[0]["alpha"] == 0.0

    vp.clear_residual_overlays()
    assert vp.residual_overlays == []
    assert vp.get_residual_overlay_state() == []
