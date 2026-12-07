"""Tests for basic rest-machining residual calculation."""

from pymodeler.core.toolpath import compute_rest_residuals, create_rough_finish_pair


def test_compute_rest_residuals_corners():
    res = compute_rest_residuals(width=50.0, height=30.0, previous_tool_diameter=10.0, current_tool_diameter=6.0)
    assert res["residual_area"] > 0
    assert len(res["regions"]) == 4
    assert res["corner_side"] == 5.0
    assert "bottom-left" in [r["name"] for r in res["regions"]]
    assert "Ø10.00" in res["notes"]


def test_compute_rest_residuals_no_previous():
    res = compute_rest_residuals(40, 20, 0.0)
    assert res["residual_area"] == 0.0
    assert res["regions"] == []


def test_rough_finish_pair_sets_rest_on_finish():
    rough, finish = create_rough_finish_pair(60, 40, 8, rough_tool_diameter=12, finish_tool_diameter=6)
    assert finish.rest_machining is True
    assert finish.previous_tool_diameter == 12
    finish.generate()
    assert "Rest residual" in finish.gcode


def test_rest_machining_emits_residual_only_paths():
    """When rest_machining is on, generate() should emit residual corner squares
    and not a full pocket path of the original size."""
    from pymodeler.core.toolpath import ToolpathJob
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=5,
        tool_diameter=4.0,
        rest_machining=True,
        previous_tool_diameter=10.0,
        name="RestFinish",
    )
    gcode = job.generate()
    assert "Rest residual" in gcode
    assert "Rest region" in gcode
    assert "bottom-left" in gcode or "bottom-right" in gcode
    # Should contain small residual moves, not the full 50-wide path as primary
    # (the residual side is ~3 mm after accounting for current tool)
    assert job.estimated_length > 0
    # Residual paths exist; full concentric pocket of original size is skipped
    assert "Rest region" in gcode
    # At least the residual squares are present
    assert gcode.count("G01 X") >= 4
    job.validate()


def test_rest_no_residual_when_tools_equal():
    from pymodeler.core.toolpath import ToolpathJob, compute_rest_residuals
    res = compute_rest_residuals(40, 20, 8.0, 8.0)
    assert res["residual_area"] == 0.0
    assert res["regions"] == []
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=3,
        tool_diameter=8.0,
        rest_machining=True,
        previous_tool_diameter=8.0,
    )
    gcode = job.generate()
    assert "No residual" in gcode or "no residual" in gcode.lower()


def test_compute_residual_mesh_prisms():
    """Residual mesh of four corner prisms is produced for a rectangular pocket."""
    from pymodeler.core.toolpath import compute_residual_mesh
    res = compute_residual_mesh(
        width=50.0, height=30.0, depth=5.0,
        previous_tool_diameter=10.0, current_tool_diameter=6.0,
    )
    assert res["mesh"] is not None
    assert res["method"] == "pure_prisms"
    assert res["residual_area"] > 0
    mesh = res["mesh"]
    assert len(mesh.vertices) == 32  # 4 boxes * 8
    assert len(mesh.faces) == 24     # 4 * 6
    assert mesh.name == "ResidualCorners"
    assert "corner prisms" in res["notes"]
    assert res["volume_estimate"] == res["residual_area"] * 5.0
    mesh.validate()


def test_compute_residual_mesh_no_residual():
    from pymodeler.core.toolpath import compute_residual_mesh
    res = compute_residual_mesh(40, 20, 3, 8.0, 8.0)
    assert res["mesh"] is None
    assert res["residual_area"] == 0.0
    assert res["method"] == "none"
