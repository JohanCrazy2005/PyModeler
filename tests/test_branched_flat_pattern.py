"""Tests for branched sheet-metal flat pattern generation and UI helpers."""
import json
import pytest

from pymodeler.core.sheet_metal import (
    generate_branched_flat_pattern,
    export_branched_flat_pattern_to_dxf,
    bend_allowance,
)


def test_branched_simple_linear():
    tree = {"length": 10.0}
    pat = generate_branched_flat_pattern(tree, thickness=1.0, radius=1.0)
    assert pat["total_length"] == pytest.approx(10.0)
    assert len(pat["polylines"]) >= 1
    assert pat["polylines"][0][1][0] == pytest.approx(10.0)


def test_branched_y_junction():
    tree = {
        "length": 20,
        "children": [
            {"bend_angle_deg": 90, "node": {"length": 10}},
            {"bend_angle_deg": -90, "node": {"length": 15}},
        ],
    }
    pat = generate_branched_flat_pattern(tree, thickness=1.0, radius=1.0, k_factor=0.33)
    ba = bend_allowance(1.0, 1.0, 90, 0.33)
    expected = 20 + 10 + 15 + 2 * ba
    assert pat["total_length"] == pytest.approx(expected, abs=0.1)
    assert len(pat["polylines"]) >= 3  # base + two children + possible arcs


def test_branched_nested():
    tree = {
        "length": 5,
        "children": [
            {
                "bend_angle_deg": 45,
                "node": {
                    "length": 8,
                    "children": [{"bend_angle_deg": -30, "node": {"length": 4}}],
                },
            }
        ],
    }
    pat = generate_branched_flat_pattern(tree)
    assert pat["total_length"] > 5 + 8 + 4
    assert "polylines" in pat
    assert "arcs" in pat


def test_branched_invalid_raises():
    with pytest.raises(ValueError):
        generate_branched_flat_pattern({"length": -1})
    with pytest.raises(ValueError):
        generate_branched_flat_pattern({"length": 1, "children": [{"bend_angle_deg": 200, "node": {"length": 1}}]})


def test_export_dxf():
    tree = {"length": 10, "children": [{"bend_angle_deg": 90, "node": {"length": 5}}]}
    pat = generate_branched_flat_pattern(tree)
    dxf = export_branched_flat_pattern_to_dxf(pat)
    assert "LWPOLYLINE" in dxf
    assert "EOF" in dxf
    assert len(dxf) > 50


def test_flat_pattern_canvas_accepts_pattern():
    """Canvas can be constructed and accept a pattern without crashing (headless)."""
    try:
        from pymodeler.ui.branched_flat_pattern_dialog import FlatPatternCanvas
    except Exception:
        pytest.skip("Qt/OpenGL not available in this environment")
    canvas = FlatPatternCanvas()
    tree = {"length": 15}
    pat = generate_branched_flat_pattern(tree)
    canvas.set_pattern(pat)
    assert canvas.pattern is not None
    canvas.reset_view()
    assert canvas._user_scale == 1.0
    canvas.set_pattern(None)
    assert canvas.pattern is None


def test_flat_pattern_canvas_zoom_pan_api():
    """Zoom and pan attributes can be adjusted and reset."""
    try:
        from pymodeler.ui.branched_flat_pattern_dialog import FlatPatternCanvas
    except Exception:
        pytest.skip("Qt/OpenGL not available in this environment")
    canvas = FlatPatternCanvas()
    tree = {"length": 20, "children": [{"bend_angle_deg": 90, "node": {"length": 10}}]}
    pat = generate_branched_flat_pattern(tree)
    canvas.set_pattern(pat)
    canvas._user_scale = 2.0
    canvas._pan = canvas._pan  # just touch
    canvas.reset_view()
    assert canvas._user_scale == pytest.approx(1.0)
    assert canvas.pattern is not None


def test_no_relief_by_default():
    tree = {"length": 10, "children": [{"bend_angle_deg": 90, "node": {"length": 5}}]}
    pat = generate_branched_flat_pattern(tree)
    assert pat.get("notches", []) == []
    assert "relief_width" in pat
    assert pat["relief_width"] == 0.0
    assert pat.get("relief_type") == "rectangular"


def test_relief_notches_added():
    tree = {
        "length": 20,
        "children": [
            {"bend_angle_deg": 90, "node": {"length": 10}},
            {"bend_angle_deg": -90, "node": {"length": 15}},
        ],
    }
    pat = generate_branched_flat_pattern(tree, relief_width=2.0, relief_depth=3.0)
    assert len(pat["notches"]) == 2
    assert len(pat["polylines"]) > 3  # flanges + arcs + notches
    # Each notch is a closed 5-point polyline (4 corners + close)
    for notch in pat["notches"]:
        assert len(notch) == 5
        assert notch[0] == notch[-1]
    assert pat["relief_width"] == 2.0
    assert pat["relief_depth"] == 3.0
    assert pat["relief_type"] == "rectangular"
    # Total length still accounts for flanges + bend allowances (notches don't change length)
    ba = bend_allowance(1.0, 1.0, 90, 0.33)
    expected = 20 + 10 + 15 + 2 * ba
    assert pat["total_length"] == pytest.approx(expected, abs=0.1)


def test_relief_zero_width_skips():
    tree = {"length": 5, "children": [{"bend_angle_deg": 45, "node": {"length": 5}}]}
    pat = generate_branched_flat_pattern(tree, relief_width=0.0, relief_depth=1.0)
    assert pat["notches"] == []
    pat2 = generate_branched_flat_pattern(tree, relief_width=1.0, relief_depth=0.0)
    assert pat2["notches"] == []


def test_nested_relief():
    tree = {
        "length": 8,
        "children": [
            {
                "bend_angle_deg": 90,
                "node": {
                    "length": 6,
                    "children": [{"bend_angle_deg": -45, "node": {"length": 4}}],
                },
            }
        ],
    }
    pat = generate_branched_flat_pattern(tree, relief_width=1.5, relief_depth=2.0)
    # Two bends => two notches
    assert len(pat["notches"]) == 2


def test_relief_type_round():
    tree = {"length": 12, "children": [{"bend_angle_deg": 90, "node": {"length": 8}}]}
    pat = generate_branched_flat_pattern(
        tree, relief_width=3.0, relief_depth=2.0, relief_type="round"
    )
    assert len(pat["notches"]) == 1
    assert pat["relief_type"] == "round"
    # Round notch is a sampled arc (more than 4 points)
    notch = pat["notches"][0]
    assert len(notch) > 5
    assert notch[0] == notch[-1]


def test_relief_type_tear_skips_notch():
    tree = {"length": 10, "children": [{"bend_angle_deg": 90, "node": {"length": 5}}]}
    pat = generate_branched_flat_pattern(
        tree, relief_width=2.0, relief_depth=2.0, relief_type="tear"
    )
    assert pat["notches"] == []
    assert pat["relief_type"] == "tear"


def test_relief_type_none_skips_notch():
    tree = {"length": 10, "children": [{"bend_angle_deg": 45, "node": {"length": 5}}]}
    pat = generate_branched_flat_pattern(
        tree, relief_width=1.0, relief_depth=1.0, relief_type="none"
    )
    assert pat["notches"] == []
    assert pat["relief_type"] == "none"


def test_relief_type_square_is_rectangular():
    tree = {"length": 10, "children": [{"bend_angle_deg": 90, "node": {"length": 5}}]}
    pat = generate_branched_flat_pattern(
        tree, relief_width=2.0, relief_depth=1.5, relief_type="square"
    )
    assert len(pat["notches"]) == 1
    assert len(pat["notches"][0]) == 5  # same as rectangular
    assert pat["relief_type"] == "square"
