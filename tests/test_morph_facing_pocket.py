"""Tests for morph and facing rectangular pocket strategies."""

from pymodeler.core.pocket_strategies import emit_rectangular_fill, estimate_fill_length
from pymodeler.core.toolpath import ToolpathJob


def test_emit_facing_with_overshoot():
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
        strategy="facing",
    )
    assert any("Facing pocket" in ln for ln in lines)
    moves = [ln for ln in lines if "G01" in ln]
    assert len(moves) >= 4
    # Overshoot means some X values outside the inset bounds
    assert any("X1.5" in ln or "X38.5" in ln for ln in lines)


def test_emit_morph_segments():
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
        strategy="morph",
    )
    assert any("Morph pocket" in ln for ln in lines)
    moves = [ln for ln in lines if ln.startswith("G01") or ln.startswith("G00")]
    assert len(moves) >= 10  # several angular steps


def test_estimate_facing_and_morph():
    f = estimate_fill_length(40, 30, 2, 6, 0.5, "facing")
    m = estimate_fill_length(40, 30, 2, 6, 0.5, "morph")
    c = estimate_fill_length(40, 30, 2, 6, 0.5, "concentric")
    assert f > c
    assert m > 10


def test_toolpath_job_facing_generate():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=2,
        tool_diameter=6,
        strategy="facing",
        stepover_fraction=0.5,
        name="facing-test",
    )
    gcode = job.generate()
    assert "Facing pocket" in gcode
    assert "M30" in gcode
    assert job.estimated_length > 40
    job.validate()


def test_toolpath_job_morph_generate():
    job = ToolpathJob(
        operation="pocket",
        width=30,
        height=20,
        depth=1.5,
        tool_diameter=4,
        strategy="morph",
        stepover_fraction=0.4,
        name="morph-test",
    )
    gcode = job.generate()
    assert "Morph pocket" in gcode
    assert "M30" in gcode
    assert job.estimated_length > 10
    job.validate()


def test_schema_accepts_morph_and_facing():
    for strat in ("morph", "facing"):
        job = ToolpathJob(
            operation="pocket",
            width=20,
            height=15,
            depth=1,
            tool_diameter=4,
            strategy=strat,
        )
        data = job.to_dict()
        assert data["strategy"] == strat
        job2 = ToolpathJob.from_dict(data)
        assert job2.strategy == strat
        job2.validate()
