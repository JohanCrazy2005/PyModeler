"""Tests for multi-setup / multi-part CAM programs."""

import pytest

from pymodeler.core.toolpath import (
    MultiSetupProgram,
    ToolpathJob,
    ToolpathValidationError,
    validate_multi_setup_data,
)


def _simple_job(name: str = "Pocket", diam: float = 6.0) -> ToolpathJob:
    return ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=2,
        tool_diameter=diam,
        depth_of_cut=2,
        name=name,
    )


def test_multi_setup_schema_ok():
    job = _simple_job()
    data = {
        "jobs": [
            {"job": job.to_dict(), "work_offset": 1},
            {"job": job.to_dict(), "work_offset": 2},
        ]
    }
    validate_multi_setup_data(data)


def test_multi_setup_generate_offsets():
    j1 = _simple_job("Setup1")
    j2 = _simple_job("Setup2")
    prog = MultiSetupProgram([(j1, 1), (j2, 2)], name="Both Sides")
    gcode = prog.generate()
    assert gcode
    assert "G54" in gcode
    assert "G55" in gcode
    assert "M30" in gcode
    assert "M05" in gcode
    assert prog.estimated_length > 0
    # Both jobs contribute
    assert "Setup1" in gcode
    assert "Setup2" in gcode
    prog.validate()


def test_multi_setup_tool_change():
    j1 = _simple_job("Rough", diam=10.0)
    j1.tool_number = 1
    j2 = _simple_job("Finish", diam=6.0)
    j2.tool_number = 2
    prog = MultiSetupProgram([(j1, 1), (j2, 1)])
    gcode = prog.generate()
    assert "M06" in gcode
    assert "tool change" in gcode.lower()


def test_multi_setup_roundtrip():
    j1 = _simple_job("A")
    j2 = _simple_job("B")
    prog = MultiSetupProgram([(j1, 1), (j2, 3)], name="RT")
    prog.generate()
    data = prog.to_dict()
    restored = MultiSetupProgram.from_dict(data)
    assert restored.name == "RT"
    assert len(restored.entries) == 2
    assert restored.entries[1][1] == 3
    assert restored.gcode == prog.gcode


def test_multi_setup_empty_raises():
    with pytest.raises(ToolpathValidationError):
        MultiSetupProgram([])


def test_multi_setup_bad_offset():
    job = _simple_job()
    with pytest.raises(ToolpathValidationError):
        MultiSetupProgram([(job, 0)])
    with pytest.raises(ToolpathValidationError):
        MultiSetupProgram([(job, 10)])
