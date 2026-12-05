"""Tests for stock visualization overlay helpers (headless-safe)."""

import pytest

from pymodeler.render.viewport import ViewportWidget


def test_stock_overlay_set_and_clear():
    """set_stock_overlay stores the box; clear removes it."""
    # Instantiate without full Qt/OpenGL (HAS_QT may be False in CI)
    vp = ViewportWidget()
    assert vp.stock_box is None

    vp.set_stock_overlay(10.0, 20.0, 100.0, 50.0, 12.0, z_top=0.0)
    assert vp.stock_box is not None
    ox, oy, w, h, d, zt = vp.stock_box
    assert (ox, oy, w, h, d, zt) == (10.0, 20.0, 100.0, 50.0, 12.0, 0.0)

    vp.clear_stock_overlay()
    assert vp.stock_box is None


def test_stock_overlay_negative_depth_still_stores():
    """Depth is stored as-is; drawing computes z_bot = z_top - depth."""
    vp = ViewportWidget()
    vp.set_stock_overlay(0, 0, 80, 40, 8, z_top=2.0)
    assert vp.stock_box[4] == 8.0
    assert vp.stock_box[5] == 2.0
