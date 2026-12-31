"""Zigzag rectangular pocket strategy."""

from pymodeler.core.pocket_strategies import emit_rectangular_fill, estimate_fill_length
from pymodeler.core.toolpath import ToolpathJob


def test_emit_zigzag_multiple_x_passes():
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
        strategy="zigzag",
    )
    assert any("Zigzag pocket" in ln for ln in lines)
    x_moves = [ln for ln in lines if ln.startswith("G01 X")]
    assert len(x_moves) >= 4


def test_emit_concentric_single_loop():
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
        strategy="concentric",
    )
    assert not any("Zigzag" in ln for ln in lines)
    assert any(ln.startswith("G01 X") for ln in lines)


def test_estimate_zigzag_longer_than_concentric():
    z = estimate_fill_length(40, 30, 2, 6, 0.5, "zigzag")
    c = estimate_fill_length(40, 30, 2, 6, 0.5, "concentric")
    assert z > c


def test_toolpath_job_still_schema_valid_with_strategy():
    job = ToolpathJob(
        operation="pocket",
        width=20,
        height=15,
        depth=1,
        tool_diameter=4,
        strategy="zigzag",
        stepover_fraction=0.4,
    )
    data = job.to_dict()
    assert data["strategy"] == "zigzag"
    # generate remains concentric until ToolpathJob is wired to pocket_strategies
    g = job.generate()
    assert "M30" in g
