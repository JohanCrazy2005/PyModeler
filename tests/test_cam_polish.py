"""Tests for CAM polish: tool numbers, better tool-change handling, rough/finish sequencing."""

import pytest

from pymodeler.core.toolpath import (
    MultiSetupProgram,
    ToolpathJob,
    ToolpathValidationError,
    create_rough_finish_pair,
)


def test_tool_number_default_and_schema():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=5,
        tool_diameter=6,
    )
    assert job.tool_number == 1
    job.validate()
    data = job.to_dict()
    assert data["tool_number"] == 1
    restored = ToolpathJob.from_dict(data)
    assert restored.tool_number == 1


def test_tool_number_custom():
    job = ToolpathJob(
        operation="contour",
        width=50,
        height=20,
        depth=3,
        tool_diameter=8,
        tool_number=3,
    )
    assert job.tool_number == 3
    job.validate()
    data = job.to_dict()
    assert data["tool_number"] == 3


def test_tool_number_invalid():
    with pytest.raises(ToolpathValidationError):
        ToolpathJob(
            operation="pocket",
            width=40,
            height=30,
            depth=5,
            tool_diameter=6,
            tool_number=0,
        )


def test_multi_setup_tool_change_improved():
    job1 = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=4,
        tool_diameter=10,
        tool_number=1,
        spindle_speed=10000,
        name="Rough",
    )
    job2 = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=4,
        tool_diameter=6,
        tool_number=2,
        spindle_speed=14000,
        name="Finish",
    )
    prog = MultiSetupProgram([(job1, 1), (job2, 1)])
    gcode = prog.generate()
    assert "M06 T2" in gcode
    assert "M05" in gcode
    assert "S14000 M03" in gcode or "S14000" in gcode
    assert "(T1 diam 10.00)" in gcode or "T1" in gcode
    assert prog.estimated_length > 0
    prog.validate()


def test_rough_finish_pair():
    rough, finish = create_rough_finish_pair(
        width=60,
        height=40,
        depth=8,
        rough_tool_diameter=12,
        finish_tool_diameter=6,
        name_prefix="Pocket",
    )
    assert rough.tool_diameter == 12
    assert finish.tool_diameter == 6
    assert rough.tool_number == 1
    assert finish.tool_number == 2
    assert "Rough" in rough.name
    assert "Finish" in finish.name
    rough.generate()
    finish.generate()
    assert rough.estimated_length > 0
    assert finish.estimated_length > 0
    # Finish should typically be longer or comparable due to smaller stepover
    rough.validate()
    finish.validate()


def test_rough_finish_in_multi_setup():
    rough, finish = create_rough_finish_pair(50, 30, 6)
    prog = MultiSetupProgram([(rough, 1, "Roughing pass"), (finish, 1, "Finishing pass")])
    gcode = prog.generate()
    assert "M06 T2" in gcode
    assert "Roughing pass" in gcode
    assert "Finishing pass" in gcode
    assert prog.gcode is not None


def test_rest_machining_residual_inset_and_comment():
    """Rest machining increases inset by residual and emits a G-code comment."""
    finish = ToolpathJob(
        operation="pocket",
        width=50,
        height=40,
        depth=5,
        tool_diameter=6.0,
        tool_number=2,
        rest_machining=True,
        previous_tool_diameter=12.0,
        name="Finish with rest",
    )
    gcode = finish.generate()
    assert "Rest machining residual" in gcode
    assert "prev tool 12.00" in gcode
    # Residual = (12-6)/2 = 3.0; inset becomes 3 + 3 = 6
    # Start point should be origin + 6
    assert "G00 X6.000 Y6.000" in gcode or "X6.000 Y6.000" in gcode
    assert finish.estimated_length > 0
    finish.validate()

    # Without rest, start is at tool_radius = 3
    normal = ToolpathJob(
        operation="pocket",
        width=50,
        height=40,
        depth=5,
        tool_diameter=6.0,
        tool_number=1,
        name="Normal",
    )
    normal_gcode = normal.generate()
    assert "Rest machining" not in normal_gcode
    assert "G00 X3.000 Y3.000" in normal_gcode or "X3.000 Y3.000" in normal_gcode
