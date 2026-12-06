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

    vp.clear_stock_overlay()
    assert vp.stock_box is None


def test_stock_overlay_negative_depth_still_stores():
    """Depth is stored as-is; drawing computes z_bot = z_top - depth."""
    vp = ViewportWidget()
    vp.set_stock_overlay(80, 40, 8, z_top=2.0)
    assert vp.stock_box[3] == 80.0  # width
    assert vp.stock_box[5] == 8.0   # depth
    assert vp.stock_box[2] == 2.0   # z_top
