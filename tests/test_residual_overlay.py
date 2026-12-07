"""Tests for residual visualization overlays in the 3D viewport (rest-machining)."""

import pytest

from pymodeler.core.toolpath import ToolpathJob, compute_rest_residuals
from pymodeler.render.viewport import ViewportWidget


def test_set_and_clear_residual_overlays():
    vp = ViewportWidget()
    regions = [
        {"name": "bottom-left", "x": 0.0, "y": 0.0, "size": 5.0},
        {"name": "bottom-right", "x": 35.0, "y": 0.0, "size": 5.0},
        {"name": "top-right", "x": 35.0, "y": 25.0, "size": 5.0},
        {"name": "top-left", "x": 0.0, "y": 25.0, "size": 5.0},
    ]
    vp.set_residual_overlays(regions, origin_x=10.0, origin_y=20.0, depth=4.0, z_top=0.0)
    assert len(vp.residual_boxes) == 4
    # First box: origin + region
    assert vp.residual_boxes[0] == (10.0, 20.0, 0.0, 5.0, 5.0, 4.0)
    assert vp.residual_boxes[1][0] == 45.0  # 10 + 35
    vp.clear_residual_overlays()
    assert len(vp.residual_boxes) == 0


def test_residual_from_rest_job():
    job = ToolpathJob(
        operation="pocket",
        width=40.0,
        height=30.0,
        depth=5.0,
        tool_diameter=6.0,
        rest_machining=True,
        previous_tool_diameter=12.0,
        name="Finish Rest",
    )
    residual = compute_rest_residuals(job.width, job.height, job.previous_tool_diameter, job.tool_diameter)
    assert residual["residual_area"] > 0
    assert len(residual["regions"]) == 4

    vp = ViewportWidget()
    vp.set_residual_overlays(
        residual["regions"],
        origin_x=job.origin_x,
        origin_y=job.origin_y,
        depth=job.depth,
    )
    assert len(vp.residual_boxes) == 4
    # All residual boxes should have positive size and matching depth
    for box in vp.residual_boxes:
        assert box[3] > 0 and box[4] > 0  # w, h
        assert box[5] == pytest.approx(job.depth)


def test_no_residual_when_tools_equal():
    residual = compute_rest_residuals(40, 30, previous_tool_diameter=6.0, current_tool_diameter=6.0)
    assert residual["residual_area"] == 0.0
    assert residual["regions"] == []
    vp = ViewportWidget()
    vp.set_residual_overlays(residual["regions"], depth=5.0)
    assert len(vp.residual_boxes) == 0


def test_zero_size_regions_ignored():
    vp = ViewportWidget()
    regions = [
        {"x": 0, "y": 0, "size": 0.0},
        {"x": 10, "y": 10, "size": -1.0},
        {"x": 5, "y": 5, "size": 3.0},
    ]
    vp.set_residual_overlays(regions, depth=2.0)
    assert len(vp.residual_boxes) == 1
    assert vp.residual_boxes[0][3] == 3.0
