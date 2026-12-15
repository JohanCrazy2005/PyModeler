"""Tests for early toolpath / G-code stubs."""

import pytest

from pymodeler.core.toolpath import (
    ToolpathJob,
    ToolpathValidationError,
    validate_toolpath_data,
)


def test_schema_validation_ok():
    data = {
        "operation": "pocket",
        "width": 50,
        "height": 30,
        "depth": 5,
        "tool_diameter": 6,
    }
    validate_toolpath_data(data)


def test_coolant_roundtrip_and_gcode():
    for mode, on_code in (("flood", "M08"), ("mist", "M07")):
        job = ToolpathJob(
            operation="pocket",
            width=40,
            height=20,
            depth=2,
            tool_diameter=4,
            coolant=mode,
        )
        job.generate()
        assert on_code in job.gcode
        assert "M09" in job.gcode
        data = job.to_dict()
        assert data["coolant"] == mode
        restored = ToolpathJob.from_dict(data)
        assert restored.coolant == mode
        restored.generate()
        assert on_code in restored.gcode
        assert "M09" in restored.gcode
        job.validate()

    # Default none emits neither
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
    )
    assert job.coolant == "none"
    job.generate()
    assert "M08" not in job.gcode
    assert "M07" not in job.gcode
    assert "M09" not in job.gcode
    job.validate()


def test_coolant_roundtrip_and_gcode():
    for mode, on_code in (("flood", "M08"), ("mist", "M07")):
        job = ToolpathJob(
            operation="pocket",
            width=40,
            height=20,
            depth=2,
            tool_diameter=4,
            coolant=mode,
        )
        job.generate()
        assert on_code in job.gcode
        assert "M09" in job.gcode
        data = job.to_dict()
        assert data["coolant"] == mode
        restored = ToolpathJob.from_dict(data)
        assert restored.coolant == mode
        restored.generate()
        assert on_code in restored.gcode
        assert "M09" in restored.gcode
        job.validate()

    # Default none emits neither
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
    )
    assert job.coolant == "none"
    job.generate()
    assert "M08" not in job.gcode
    assert "M07" not in job.gcode
    assert "M09" not in job.gcode
    job.validate()


def test_coolant_dwell_roundtrip_and_gcode():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        coolant="flood",
        coolant_dwell=2.5,
    )
    job.generate()
    assert "M08" in job.gcode
    assert "G4 P2.500" in job.gcode
    assert "M09" in job.gcode
    data = job.to_dict()
    assert data["coolant_dwell"] == 2.5
    restored = ToolpathJob.from_dict(data)
    assert restored.coolant_dwell == 2.5
    restored.generate()
    assert "G4 P2.500" in restored.gcode
    job.validate()

    # Zero dwell does not emit G4
    job0 = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        coolant="mist",
        coolant_dwell=0.0,
    )
    job0.generate()
    assert "M07" in job0.gcode
    assert "G4" not in job0.gcode
    job0.validate()

    # Dwell ignored when coolant is none
    job_none = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        coolant="none",
        coolant_dwell=5.0,
    )
    job_none.generate()
    assert "G4" not in job_none.gcode
    job_none.validate()


def test_origin_offset_roundtrip_and_gcode():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        origin_x=10.0,
        origin_y=5.0,
    )
    job.generate()
    assert "X12.000 Y7.000" in job.gcode  # inset = 2, so 2+10, 2+5
    data = job.to_dict()
    assert data["origin_x"] == 10.0
    assert data["origin_y"] == 5.0
    restored = ToolpathJob.from_dict(data)
    assert restored.origin_x == 10.0
    assert restored.origin_y == 5.0
    restored.generate()
    assert "X12.000 Y7.000" in restored.gcode
    job.validate()

    # Default origin is zero
    job0 = ToolpathJob(operation="pocket", width=40, height=20, depth=2, tool_diameter=4)
    assert job0.origin_x == 0.0
    assert job0.origin_y == 0.0
    job0.generate()
    assert "X2.000 Y2.000" in job0.gcode
    job0.validate()
