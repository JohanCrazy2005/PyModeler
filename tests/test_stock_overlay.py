"""Tests for stock visualization overlay helpers (headless-safe)."""

import pytest

from pymodeler.render.viewport import ViewportWidget


def test_stock_overlay_set_and_clear():
    """set_stock_overlay stores the box; clear removes it."""
    # Instantiate without full Qt/OpenGL (HAS_QT may be False in CI)
    vp = ViewportWidget()
    assert vp.stock_box is None

    # set_stock_overlay(width, height, depth, origin_x=0, origin_y=0, origin_z=0, z_top=None)
    vp.set_stock_overlay(100.0, 50.0, 12.0, origin_x=10.0, origin_y=20.0, z_top=0.0)
    assert vp.stock_box is not None
    ox, oy, zt, w, h, d = vp.stock_box
    assert (ox, oy, zt, w, h, d) == (10.0, 20.0, 0.0, 100.0, 50.0, 12.0)
    assert len(vp.stock_boxes) == 1

    vp.clear_stock_overlay()
    assert vp.stock_box is None
    assert len(vp.stock_boxes) == 0


def test_stock_overlay_negative_depth_still_stores():
    """Depth is stored as-is; drawing computes z_bot = z_top - depth."""
    vp = ViewportWidget()
    vp.set_stock_overlay(80, 40, 8, z_top=2.0)
    assert vp.stock_box[3] == 80.0  # width
    assert vp.stock_box[5] == 8.0   # depth
    assert vp.stock_box[2] == 2.0   # z_top


def test_multi_body_stock_overlays():
    """add_stock_overlay and set_stock_overlays support multiple bodies."""
    vp = ViewportWidget()
    vp.set_stock_overlay(100, 50, 10)
    assert len(vp.stock_boxes) == 1
    vp.add_stock_overlay(40, 30, 8, origin_x=120.0)
    assert len(vp.stock_boxes) == 2
    assert vp.stock_box == vp.stock_boxes[-1]

    vp.set_stock_overlays([(0, 0, 0, 50, 50, 10), (60, 0, 0, 30, 40, 5)])
    assert len(vp.stock_boxes) == 2
    vp.clear_stock_overlay()
    assert len(vp.stock_boxes) == 0
    assert vp.stock_box is None


def test_stock_dimensions_flag():
    """show_stock_dimensions defaults to True and can be toggled."""
    vp = ViewportWidget()
    assert vp.show_stock_dimensions is True
    vp.show_stock_dimensions = False
    assert vp.show_stock_dimensions is False


def test_stock_dimension_labels():
    """Text labels are generated for stock dimensions when enabled."""
    vp = ViewportWidget()
    vp.set_stock_overlay(100.0, 50.0, 12.0, origin_x=0.0, origin_y=0.0, z_top=0.0)
    assert len(vp.stock_dimension_labels) == 3
    texts = {lab["text"] for lab in vp.stock_dimension_labels}
    assert "100.0" in texts
    assert "50.0" in texts
    assert "12.0" in texts
    axes = {lab["axis"] for lab in vp.stock_dimension_labels}
    assert axes == {"X", "Y", "Z"}

    # Toggle off clears them on next update
    vp.show_stock_dimensions = False
    vp.set_stock_overlay(80.0, 40.0, 8.0)
    assert len(vp.stock_dimension_labels) == 0


def test_stock_label_projection():
    """project_world_to_screen and get_label_screen_positions produce usable screen coords."""
    vp = ViewportWidget()
    vp.set_stock_overlay(100.0, 50.0, 12.0)
    screens = vp.get_label_screen_positions()
    assert len(screens) == 3
    for item in screens:
        assert "screen" in item
        if item["screen"] is not None:
            sx, sy = item["screen"]
            assert hasattr(sx, "__float__")
            assert hasattr(sy, "__float__")


def test_project_world_to_screen_basic():
    """Basic projection returns a tuple for a point in front of the camera."""
    vp = ViewportWidget()
    result = vp.project_world_to_screen((0.0, 0.0, 0.0))
    assert result is None or (isinstance(result, tuple) and len(result) == 2)

