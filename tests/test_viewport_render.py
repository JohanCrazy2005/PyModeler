"""Tests that moderngl overlay drawing is wired (skipped when no GL context)."""

import pytest

from pymodeler.render.viewport import ViewportWidget


def test_viewport_has_moderngl_hooks():
    """The class exposes the GL entry points used for overlay drawing."""
    assert hasattr(ViewportWidget, "initializeGL")
    assert hasattr(ViewportWidget, "paintGL")
    assert hasattr(ViewportWidget, "_draw_lines")


def test_overlay_data_survives_without_context():
    vp = ViewportWidget()
    vp.set_toolpath_overlay([[(0.0, 0.0), (5.0, 0.0)]], z=-1.0)
    vp.set_stock_overlay(10, 8, 2)
    assert len(vp.toolpath_segments_3d) == 1
    assert vp.stock_box is not None
    # Calling paintGL with no context must not raise
    vp.paintGL()
    vp.close() if hasattr(vp, "close") else None
