"""Tests for helical entry refinements in ToolpathJob."""

from pymodeler.core.toolpath import ToolpathJob


def test_helical_entry_emits_arcs():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=6,
        tool_diameter=6,
        helical_entry=True,
        helix_radius=3.0,
        helix_pitch=1.5,
        lead_arc_cmd="G03",
    )
    gcode = job.generate()
    assert "(Helical entry" in gcode
    assert "G03" in gcode
    assert "R3.000" in gcode
    assert "Z-1.500" in gcode or "Z-3.000" in gcode
    job.validate()
    data = job.to_dict()
    restored = ToolpathJob.from_dict(data)
    assert restored.helical_entry is True
    assert restored.helix_radius == 3.0
    restored.generate()
    assert "(Helical entry" in restored.gcode


def test_helical_entry_disabled_uses_straight_plunge():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=4,
        tool_diameter=6,
        helical_entry=False,
    )
    gcode = job.generate()
    assert "(Helical entry" not in gcode
    assert "G01 Z-4.000" in gcode
    job.validate()
