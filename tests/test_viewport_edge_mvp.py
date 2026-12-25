import os
os.environ.setdefault("PYMODELER_HEADLESS", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtWidgets import QApplication
_app = QApplication.instance() or QApplication([])

"""Tests for persistent edge VAO and MVP / color uniform support."""

from pymodeler.render.viewport import ViewportWidget
from pymodeler.core.mesh import create_cube


class _Obj:
    def __init__(self, name, mesh):
        self.name = name
        self.mesh = mesh


class _Scene:
    def __init__(self, objects):
        self.objects = objects


def test_set_mvp_matrix_stores_and_reports():
    vp = ViewportWidget()
    # Identity-like 16 floats
    identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    vp.set_mvp_matrix(identity)
    status = vp.get_edge_highlight_shader_status()
    assert status["mvp_set"] is True
    assert status["vao_persistent"] is False  # not yet drawn


def test_set_edge_color():
    vp = ViewportWidget()
    vp.set_edge_color(1.0, 0.2, 0.2)
    status = vp.get_edge_highlight_shader_status()
    assert status["edge_color"] == [1.0, 0.2, 0.2]


def test_paint_gl_with_mvp_prepares_upload_flags():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _Scene([_Obj("Box", cube)])
    vp.set_scene(scene)
    vp.set_highlight_edges(True)
    vp.set_mvp_matrix([1] * 16)
    vp.set_edge_color(0.8, 0.8, 1.0)
    vp._shader_compiled = True  # force entry into draw path
    vp.paintGL()

    status = vp.get_edge_highlight_shader_status()
    prepared = status["last_paint_prepared"]
    assert prepared["segment_count"] == 12
    assert prepared.get("draw_attempted") is True
    # In headless, mvp_uploaded may be False (no GL), but the path must not raise
    # and the matrix must still be stored
    assert status["mvp_set"] is True
    assert status["edge_color"] == [0.8, 0.8, 1.0]


def test_mvp_accepts_numpy_like():
    import numpy as np
    vp = ViewportWidget()
    mat = np.eye(4)
    vp.set_mvp_matrix(mat)
    status = vp.get_edge_highlight_shader_status()
    assert status["mvp_set"] is True
