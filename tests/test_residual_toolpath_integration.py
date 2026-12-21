"""Tests for deeper residual volume integration into rest-machining toolpaths."""
import pytest

from pymodeler.core.mesh import Mesh, create_cube
from pymodeler.core.toolpath import (
    ToolpathJob,
    create_stock_box,
    compute_residual_against_stock,
    extract_clearing_regions_from_mesh,
    attach_boolean_residual,
)


def test_extract_regions_from_simple_box():
    mesh = create_cube(10.0, name="box")
    regions = extract_clearing_regions_from_mesh(mesh, tool_diameter=2.0)
    assert len(regions) >= 1
    r = regions[0]
    assert "center" in r
    assert r["width"] > 0 and r["height"] > 0
    # After inset the clearable size should be smaller than original
    assert r["width"] <= 10.0


def test_extract_regions_empty():
    assert extract_clearing_regions_from_mesh(None) == []
    # Valid minimal mesh that has no usable area after checks
    tiny = Mesh(vertices=[[0,0,0],[0.001,0,0],[0,0.001,0]], faces=[[0,1,2]], name="tiny")
    # May or may not produce a region depending on size filter; just ensure no crash
    regions = extract_clearing_regions_from_mesh(tiny, tool_diameter=10.0)
    assert isinstance(regions, list)


def test_attach_boolean_residual_and_generate():
    # Stock box larger than a smaller machined cube inside it
    stock = create_stock_box(50.0, 40.0, 10.0, name="Stock")
    # Small cube as "machined" (simulates previous removal)
    machined = create_cube(20.0, name="Machined")
    # Shift it so residual exists (cube from 0,0,0)
    job = ToolpathJob(
        width=50.0,
        height=40.0,
        depth=5.0,
        tool_diameter=6.0,
        rest_machining=True,
        previous_tool_diameter=12.0,
        name="RestFinish",
    )
    result = attach_boolean_residual(job, stock, machined)
    assert "residual_regions" in job.metadata
    assert "residual_method" in job.metadata
    # Generate and check that G-code mentions Boolean regions when mesh succeeded
    gcode = job.generate()
    assert "G21" in gcode
    if result.get("mesh") is not None and job.metadata["residual_regions"]:
        assert "Boolean residual" in gcode or "residual region" in gcode.lower()
    # Always produces valid gcode
    assert "M30" in gcode
    assert job.estimated_length > 0


def test_generate_falls_back_without_regions():
    job = ToolpathJob(
        width=40.0,
        height=30.0,
        depth=5.0,
        tool_diameter=6.0,
        rest_machining=True,
        previous_tool_diameter=10.0,
    )
    # No residual_regions attached
    gcode = job.generate()
    assert "Rest region" in gcode or "Rest machining" in gcode
    assert "M30" in gcode
