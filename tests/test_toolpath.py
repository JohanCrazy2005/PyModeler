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
