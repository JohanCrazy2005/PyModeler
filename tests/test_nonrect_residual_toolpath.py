"""Tests for wiring non-rectangular residual mesh into rest-machining toolpaths."""

import pytest

from pymodeler.core.toolpath import (
    compute_nonrect_residual_mesh,
    extract_clearing_regions_from_mesh,
    ToolpathJob,
)


def test_nonrect_residual_as_toolpath_body():
    """compute_nonrect_residual_mesh result can be used as residual body for ToolpathJob."""
    profile = [[0.0, 0.0], [80.0, 0.0], [80.0, 60.0], [0.0, 60.0]]
    result = compute_nonrect_residual_mesh(
        profile_points=profile,
        depth=8.0,
        previous_tool_diameter=10.0,
        current_tool_diameter=4.0,
    )
    assert result["mesh"] is not None
    assert result["method"] == "pure_offset_prisms"
    assert result["residual_area"] > 0

    # Extract clearing regions from the non-rect residual mesh
    regions = extract_clearing_regions_from_mesh(result["mesh"], tool_diameter=4.0)
    assert len(regions) >= 1
    assert "center" in regions[0]
    assert regions[0]["width"] > 0

    # Attach to a rest-machining job and generate
    job = ToolpathJob(
        width=80.0,
        height=60.0,
        depth=8.0,
        tool_diameter=4.0,
        rest_machining=True,
        previous_tool_diameter=10.0,
        name="NonRectRest",
    )
    job.metadata["residual_regions"] = regions
    job.metadata["residual_method"] = result["method"]
    gcode = job.generate()
    assert "residual" in gcode.lower()
    assert "M30" in gcode
    assert job.estimated_length > 0
    job.validate()
