"""Tests for sketch-driven profile toolpaths with arc segments."""

import pytest

from pymodeler.core.sketch import Sketch, extract_profile_segments
from pymodeler.core.toolpath import generate_sketch_profile_gcode


def test_extract_arc_segment():
    sk = Sketch()
    # Simple arc from 0 to 90 deg
    c = sk.add_point(0, 0)
    sk.add_arc(center=c, radius=10, start_angle=0, end_angle=90)
    # Close with lines to make cycle (approx)
    p1 = sk.add_point(10, 0)
    p2 = sk.add_point(0, 10)
    sk.add_line(p1, c)
    sk.add_line(c, p2)
    # Force endpoints
    profiles = extract_profile_segments(sk)
    assert len(profiles) >= 1
    segs = profiles[0]["segments"]
    assert any(s["type"] == "arc" for s in segs)


def test_generate_gcode_has_arc():
    sk = Sketch()
    c = sk.add_point(0, 0)
    sk.add_arc(center=c, radius=20, start_angle=0, end_angle=180)
    p_start = sk.add_point(20, 0)
    p_end = sk.add_point(-20, 0)
    sk.add_line(p_start, c)
    sk.add_line(c, p_end)
    gcode = generate_sketch_profile_gcode(sk, depth=2, tool_diameter=4)
    assert "G03" in gcode or "G02" in gcode
    assert "G01" in gcode
    assert "M30" in gcode
    assert gcode.count("G00") >= 2
