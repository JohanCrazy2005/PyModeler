"""Tests for spiral and archimedean rectangular pocket strategies."""

from pymodeler.core.pocket_strategies import emit_rectangular_fill, estimate_fill_length
from pymodeler.core.toolpath import ToolpathJob


def test_emit_spiral_multiple_loops():
    lines = []
    emit_rectangular_fill(
        lines,
        origin_x=0,
        origin_y=0,
        width=40,
        height=30,
        tool_r=3,
        feed=500,
        stepover_fraction=0.5,
        tool_diameter=6,
        strategy="spiral",
    )
    assert any("Spiral pocket" in ln for ln in lines)
    x_moves = [ln for ln in lines if "G01 X" in ln]
    assert len(x_moves) >= 4  # at least one full loop


def test_emit_archimedean_segments():
    lines = []
    emit_rectangular_fill(
        lines,
        origin_x=0,
        origin_y=0,
        width=40,
        height=30,
        tool_r=3,
        feed=500,
        stepover_fraction=0.5,
        tool_diameter=6,
        strategy="archimedean",
    )
    assert any("Archimedean pocket" in ln for ln in lines)
    moves = [ln for ln in lines if ln.startswith("G01") or ln.startswith("G00")]
    assert len(moves) >= 8


def test_estimate_spiral_longer_than_single_concentric():
    s = estimate_fill_length(40, 30, 2, 6, 0.5, "spiral")
    c = estimate_fill_length(40, 30, 2, 6, 0.5, "concentric")
    assert s > c


def test_toolpath_job_spiral_generate():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=2,
        tool_diameter=6,
        strategy="spiral",
        stepover_fraction=0.5,
        name="spiral-test",
    )
    gcode = job.generate()
    assert "Spiral pocket" in gcode
    assert "M30" in gcode
    assert job.estimated_length > 40
    job.validate()


def test_toolpath_job_archimedean_generate():
    job = ToolpathJob(
        operation="pocket",
        width=30,
        height=20,
        depth=1.5,
        tool_diameter=4,
        strategy="archimedean",
        stepover_fraction=0.4,
        name="arch-test",
    )
    gcode = job.generate()
    assert "Archimedean pocket" in gcode
    assert "M30" in gcode
    assert job.estimated_length > 10
    job.validate()


def test_schema_accepts_spiral_strategy():
    job = ToolpathJob(
        operation="pocket",
        width=20,
        height=15,
        depth=1,
        tool_diameter=4,
        strategy="spiral",
    )
    data = job.to_dict()
    assert data["strategy"] == "spiral"
    job2 = ToolpathJob.from_dict(data)
    assert job2.strategy == "spiral"
