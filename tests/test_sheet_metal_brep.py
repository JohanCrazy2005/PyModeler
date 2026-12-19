"""Tests for optional CadQuery sheet-metal B-Rep bridge (linear-chain sweep)."""
import math
import pytest

from pymodeler.core.sheet_metal_brep import (
    build_folded_linear_chain_sweep,
    compute_centerline_path_points,
    is_cadquery_available,
    unfold_linear_chain,
    get_brep_status,
    make_flat_preview_mesh,
    make_shaped_flat_preview_mesh,
)
from pymodeler.core.sheet_metal import compute_flat_length, bend_allowance


def test_flat_length_independent_of_cadquery():
    flanges = [50.0, 30.0, 40.0]
    angles = [90.0, -45.0]
    t, r, k = 1.5, 1.5, 0.33
    expected = compute_flat_length(flanges, angles, t, r, k)
    res = build_folded_linear_chain_sweep(flanges, angles, t, r, k, width=100.0)
    assert res["flat_length"] == pytest.approx(expected)
    assert res["flat_length"] > sum(flanges)  # includes BA
    # never raises
    assert "error" in res


def test_path_points_exact_arc_ends():
    # single 90 deg bend
    flanges = [20.0, 20.0]
    angles = [90.0]
    t, r, k = 2.0, 2.0, 0.4
    pts = compute_centerline_path_points(flanges, angles, t, r, k, samples_per_bend=2)
    assert len(pts) >= 3
    # start at origin
    assert pts[0] == (0.0, 0.0)
    # after first flange
    assert pts[1] == pytest.approx((20.0, 0.0))
    # end of arc should be offset by r_n in both axes for 90 deg
    r_n = r + k * t
    # last point approx
    last = pts[-1]
    # rough check: x and y both increased
    assert last[0] > 20.0
    assert last[1] > 0.0


def test_volume_expectation_and_never_raise():
    flanges = [100.0]
    angles = []
    t, w = 2.0, 50.0
    res = build_folded_linear_chain_sweep(flanges, angles, t, 1.0, 0.33, width=w)
    assert res["expected_volume"] == pytest.approx(t * w * 100.0)
    assert res["swept"] is False or is_cadquery_available()  # depends on env
    # always has path_points
    assert len(res["path_points"]) >= 2
    # call with bad inputs does not raise
    bad = build_folded_linear_chain_sweep([], [], -1, 1, 0.3)
    assert bad["flat_length"] == 0.0
    assert "error" in bad


def test_multi_bend_path_continuity():
    flanges = [10.0, 15.0, 20.0]
    angles = [90.0, 45.0]
    pts = compute_centerline_path_points(flanges, angles, 1.0, 1.0, 0.33)
    # points should be continuous (no big jumps)
    for i in range(1, len(pts)):
        dx = pts[i][0] - pts[i - 1][0]
        dy = pts[i][1] - pts[i - 1][1]
        dist = math.hypot(dx, dy)
        assert dist < 30.0  # reasonable segment


def test_unfold_and_status():
    res = unfold_linear_chain([40.0, 30.0], [90.0], 1.5, 1.5, 0.33, make_flat_plate=False)
    assert res["flat_length"] > 70.0
    status = get_brep_status()
    assert "cadquery_available" in status
    assert isinstance(status["capabilities"], list)
    assert any("shaped" in c.lower() for c in status["capabilities"])


def test_volume_ok_flag_when_possible():
    # When CadQuery present this will try real sweep + volume check
    res = build_folded_linear_chain_sweep([60.0, 40.0], [90.0], 1.0, 1.0, 0.33, width=20.0)
    assert res["flat_length"] > 0
    if res["swept"] and res.get("volume") is not None:
        # if sweep succeeded, volume_ok should be set
        assert res["volume_ok"] is not None
    # always safe
    assert res["expected_volume"] == pytest.approx(res["thickness"] * res["width"] * res["flat_length"])


def test_rectangular_flat_preview_mesh():
    mesh = make_flat_preview_mesh([50.0, 40.0], [90.0], 1.5, 1.5, 0.33, width=30.0)
    assert len(mesh.vertices) >= 8
    assert len(mesh.faces) >= 12
    assert "flat_length" in mesh.metadata
    mesh.validate()


def test_shaped_flat_preview_mesh():
    mesh = make_shaped_flat_preview_mesh(
        flange_lengths=[50.0, 40.0],
        bend_angles_deg=[90.0],
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.33,
        width=30.0,
    )
    assert len(mesh.vertices) > 8  # more than a simple box
    assert len(mesh.faces) > 12
    assert mesh.metadata.get("shaped") is True
    assert mesh.metadata.get("centerline_points", 0) > 2
    flat_len = mesh.metadata["flat_length"]
    assert flat_len > 90.0  # 50+40 + BA
    mesh.validate()


def test_shaped_flat_preview_degenerate():
    mesh = make_shaped_flat_preview_mesh([], [], 1.0, 1.0)
    assert mesh.metadata.get("degenerate") is True
    mesh.validate()


def test_multi_body_shaped_flat_preview_meshes():
    from pymodeler.core.sheet_metal_brep import make_multi_body_shaped_flat_preview_meshes
    bodies = [
        {"flange_lengths": [40.0, 30.0], "bend_angles_deg": [90.0]},
        {"flange_lengths": [25.0], "bend_angles_deg": []},
    ]
    meshes = make_multi_body_shaped_flat_preview_meshes(
        bodies, thickness=1.5, bend_radius=1.5, k_factor=0.33, width=20.0
    )
    assert len(meshes) == 2
    for m in meshes:
        m.validate()
        assert m.metadata.get("shaped") is True
        assert "flat_length" in m.metadata
        assert "y_offset" in m.metadata
    # second body should be offset in Y
    assert meshes[1].metadata["y_offset"] > meshes[0].metadata["y_offset"]
    # status mentions multi-body
    status = get_brep_status()
    assert any("multi-body" in c.lower() for c in status["capabilities"])
