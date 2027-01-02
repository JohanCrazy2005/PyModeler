"""Tests for lead-in / lead-out length support on ToolpathJob."""

from pymodeler.core.toolpath import ToolpathJob


def test_lead_in_out_emitted_in_gcode():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=2,
        tool_diameter=6,
        lead_in_length=5.0,
        lead_out_length=3.0,
    )
    gcode = job.generate()
    assert "(Lead-in length 5.000)" in gcode
    assert "(Lead-out length 3.000)" in gcode
    assert "G00 X" in gcode  # lead-in rapid
    assert job.estimated_length > 0


def test_zero_lead_lengths_no_extra_moves():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=2,
        tool_diameter=6,
        lead_in_length=0.0,
        lead_out_length=0.0,
    )
    gcode = job.generate()
    assert "Lead-in" not in gcode
    assert "Lead-out" not in gcode


def test_lead_lengths_roundtrip():
    job = ToolpathJob(lead_in_length=2.5, lead_out_length=1.5)
    data = job.to_dict()
    restored = ToolpathJob.from_dict(data)
    assert restored.lead_in_length == 2.5
    assert restored.lead_out_length == 1.5
