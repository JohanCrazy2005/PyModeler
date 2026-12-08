"""Tests for G-code export helpers and post-processor stubs."""

from pathlib import Path

from pymodeler.core.toolpath import ToolpathJob
from pymodeler.io.gcode import apply_post, export_gcode


def test_apply_post_generic():
    g = "G00 X0 Y0\n"
    assert apply_post(g, "generic") == g


def test_apply_post_linuxcnc():
    g = "G00 X0 Y0\n"
    out = apply_post(g, "linuxcnc")
    assert out.startswith("(PyModeler LinuxCNC post)")
    assert "G00 X0 Y0" in out


def test_apply_post_grbl():
    g = "G01 X10 Y0\n"
    out = apply_post(g, "grbl")
    assert "G21" in out
    assert "G90" in out


def test_export_gcode(tmp_path: Path):
    job = ToolpathJob(
        operation="pocket",
        width=20,
        height=15,
        depth=2,
        tool_diameter=4,
        name="ExportTest",
    )
    job.generate()
    out = tmp_path / "test.nc"
    export_gcode(job, out, post="linuxcnc")
    text = out.read_text(encoding="utf-8")
    assert text.startswith("(PyModeler LinuxCNC post)")
    assert "G01" in text or "G00" in text
