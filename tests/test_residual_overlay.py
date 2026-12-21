"""Tests for residual overlay helpers (UI wiring is smoke-tested via import when Qt available)."""

from pymodeler.core.toolpath import compute_residual_mesh, compute_rest_residuals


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
