"""Tests for tool-table radius lookup and G41/G42 wear / compensation modes."""

from pymodeler.core.toolpath import (
    ToolpathJob,
    lookup_tool_diameter,
    resolve_compensation,
    DEFAULT_TOOL_TABLE,
)


def test_lookup_default_table():
    assert lookup_tool_diameter(1) == 6.0
    assert lookup_tool_diameter(2) == 3.175
    assert lookup_tool_diameter(99, fallback=5.0) == 5.0


def test_lookup_custom_table():
    table = {1: 8.0, "3": 4.0}
    assert lookup_tool_diameter(1, table) == 8.0
    assert lookup_tool_diameter(3, table) == 4.0
    assert lookup_tool_diameter(5, table, fallback=2.0) == 2.0


def test_resolve_compensation_basic():
    info = resolve_compensation("G41", 1, 6.0)
    assert info["active"] is True
    assert info["code"] == "G41"
    assert info["d_register"] == 1
    assert abs(info["radius"] - 3.0) < 1e-6
    assert info["wear"] == 0.0
    assert info["mode"] == "control"


def test_resolve_compensation_wear_and_table():
    meta = {
        "tool_table": {2: 10.0},
        "wear_offset": 0.05,
        "d_register": 5,
        "compensation_mode": "control",
    }
    info = resolve_compensation("G42", 2, 6.0, meta)
    assert info["code"] == "G42"
    assert info["d_register"] == 5
    assert abs(info["radius"] - (5.0 + 0.05)) < 1e-6
    assert info["wear"] == 0.05
    assert "wear=+0.050" in info["notes"]


def test_generate_emits_compensation_with_notes():
    job = ToolpathJob(
        width=40,
        height=20,
        depth=2,
        tool_diameter=6.0,
        tool_number=1,
        compensation="G41",
        metadata={"wear_offset": 0.02, "d_register": 3},
    )
    gcode = job.generate()
    assert "G41 D3" in gcode
    assert "G40" in gcode
    assert "wear=+0.020" in gcode or "R=" in gcode
    assert "(Compensation" in gcode


def test_generate_computer_mode_comment_only():
    job = ToolpathJob(
        width=30,
        height=20,
        depth=1,
        compensation="G42",
        metadata={"compensation_mode": "computer", "wear_offset": -0.01},
    )
    gcode = job.generate()
    assert "G42" not in gcode or "Computer compensation" in gcode
    assert "G40" not in gcode
    assert "Computer compensation" in gcode
