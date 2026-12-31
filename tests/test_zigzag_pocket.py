"""Zigzag rectangular pocket strategy."""

from pymodeler.core.toolpath import ToolpathJob


def test_zigzag_emits_multiple_x_passes():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=2,
        tool_diameter=6,
        stepover_fraction=0.5,
        strategy="zigzag",
        name="zigzag-test",
    )
    gcode = job.generate()
    assert "Zigzag pocket" in gcode
    # Multiple horizontal moves expected
    x_moves = [ln for ln in gcode.splitlines() if ln.startswith("G01 X")]
    assert len(x_moves) >= 4
    assert "M30" in gcode
    assert job.estimated_length > 40  # longer than single contour


def test_concentric_still_single_loop():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=2,
        tool_diameter=6,
        strategy="concentric",
        name="concentric-test",
    )
    gcode = job.generate()
    assert "Zigzag pocket" not in gcode
    assert "G01" in gcode
    assert "M30" in gcode


def test_zigzag_schema_roundtrip():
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
    job2 = ToolpathJob.from_dict(data)
    assert job2.strategy == "zigzag"
    g = job2.generate()
    assert "Zigzag" in g
