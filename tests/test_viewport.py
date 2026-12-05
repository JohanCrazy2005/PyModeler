"""Tests for the OpenGL viewport widget (graceful under offscreen)."""

import pytest
from PyQt6.QtWidgets import QApplication


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_viewport_construct(qapp):
    from pymodeler.render.viewport import ViewportWidget
    vp = ViewportWidget()
    assert vp is not None
    vp.close()


def test_viewport_camera_defaults(qapp):
    from pymodeler.render.viewport import ViewportWidget, Camera
    cam = Camera()
    assert cam.distance > 0
    vp = ViewportWidget()
    assert vp.camera.distance > 0
    vp.close()


def test_viewport_toolpath_overlay(qapp):
    """Viewport accepts and stores a toolpath overlay without requiring GL context."""
    from pymodeler.render.viewport import ViewportWidget
    vp = ViewportWidget()
    segments = [[(0.0, 0.0), (10.0, 0.0), (10.0, 5.0)], [(0.0, 5.0), (5.0, 5.0)]]
    vp.set_toolpath_overlay(segments, z=1.0)
    assert len(vp.toolpath_segments_3d) == 2
    assert len(vp.toolpath_segments_3d[0]) == 3
    assert abs(vp.toolpath_segments_3d[0][1][0] - 10.0) < 1e-5
    assert abs(vp.toolpath_segments_3d[0][0][2] - 1.0) < 1e-5
    vp.clear_toolpath_overlay()
    assert len(vp.toolpath_segments_3d) == 0
    vp.close()


def test_viewport_stock_overlay(qapp):
    """Viewport accepts and stores a stock box overlay without requiring GL context."""
    from pymodeler.render.viewport import ViewportWidget
    vp = ViewportWidget()
    assert vp.stock_box is None
    vp.set_stock_overlay(width=50.0, height=30.0, depth=5.0, origin_x=2.0, origin_y=-1.0)
    assert vp.stock_box is not None
    ox, oy, oz, w, h, d = vp.stock_box
    assert ox == 2.0
    assert oy == -1.0
    assert oz == 0.0
    assert w == 50.0
    assert h == 30.0
    assert d == 5.0
    vp.clear_stock_overlay()
    assert vp.stock_box is None
    vp.close()
