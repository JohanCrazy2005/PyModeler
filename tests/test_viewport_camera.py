"""Tests for Camera orbit / pan / zoom and ViewportWidget wiring (headless-safe)."""

import math
import numpy as np
import pytest

from pymodeler.render.viewport import Camera, ViewportWidget


def test_camera_orbit_clamps_elevation():
    cam = Camera()
    cam.elevation = 80.0
    cam.orbit(10.0, 20.0)
    assert cam.elevation == 89.0
    cam.orbit(0.0, -200.0)
    assert cam.elevation == -89.0
    # Azimuth wraps
    cam.azimuth = 350.0
    cam.orbit(20.0, 0.0)
    assert abs(cam.azimuth - 10.0) < 1e-5 or abs(cam.azimuth - 370.0 % 360) < 1e-5


def test_camera_pan_moves_target():
    cam = Camera()
    orig = cam.target.copy()
    cam.pan(100.0, 0.0)
    assert not np.allclose(cam.target, orig)
    # Distance-scaled movement
    cam2 = Camera()
    cam2.distance = 100.0
    cam2.pan(100.0, 0.0)
    dist1 = np.linalg.norm(cam.target - orig)
    dist2 = np.linalg.norm(cam2.target - cam2.target * 0)  # just ensure it moved
    assert np.linalg.norm(cam2.target) > 0


def test_camera_zoom_clamps():
    cam = Camera()
    cam.distance = 10.0
    cam.zoom(-5000.0)  # zoom in hard
    assert cam.distance >= 1.0
    cam.distance = 5000.0
    cam.zoom(5000.0)  # zoom out hard
    assert cam.distance <= 10000.0
    # Normal zoom changes distance
    cam.distance = 200.0
    cam.zoom(100.0)
    assert cam.distance != 200.0


def test_camera_get_eye():
    cam = Camera()
    eye = cam.get_eye()
    # Eye should be roughly distance away from target
    dist = np.linalg.norm(eye - cam.target)
    assert abs(dist - cam.distance) < 1e-3


def test_viewport_camera_methods_do_not_crash():
    try:
        from PyQt6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        vp = ViewportWidget()
    except Exception:
        pytest.skip("Qt/OpenGL not available in this environment")
    vp.camera.orbit(15.0, -10.0)
    vp.camera.pan(50.0, 30.0)
    vp.camera.zoom(200.0)
    eye = vp.camera.get_eye()
    assert eye.shape == (3,)
    # Projection still works after camera change
    scr = vp.project_world_to_screen([0.0, 0.0, 0.0])
    assert scr is not None
    vp.close()
