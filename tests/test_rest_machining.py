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
