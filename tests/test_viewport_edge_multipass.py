"""Tests for multi-pass edge colors (base vs selection)."""

import os
os.environ.setdefault("PYMODELER_HEADLESS", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

_app = QApplication.instance() or QApplication([])

from pymodeler.render.viewport import ViewportWidget
from pymodeler.core.mesh import create_cube


class _Obj:
    def __init__(self, name, mesh):
        self.name = name
        self.mesh = mesh


class _Scene:
    def __init__(self, objects, selected=None):
        self.objects = objects
        self._selected = set(selected or [])

    def is_selected(self, name):
        return name in self._selected


def test_base_and_selection_colors_stored():
    vp = ViewportWidget()
    vp.set_base_edge_color(0.1, 0.2, 0.3)
    vp.set_edge_color(1.0, 0.5, 0.0)
    status = vp.get_edge_highlight_shader_status()
    assert status["base_edge_color"] == [0.1, 0.2, 0.3]
    assert status["edge_color"] == [1.0, 0.5, 0.0]
    assert status["multi_pass_edge_colors"] is True


def test_unselected_edges_go_to_base_pass():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _Scene([_Obj("Box", cube)], selected=[])
    vp.set_scene(scene)
    vp.set_highlight_edges(True)
    data = vp.get_edge_draw_data()
    assert data["multi_pass"] is True
    assert data["base_segment_count"] == 12
    assert data["selection_segment_count"] == 0
    assert data["segment_count"] == 12
    assert data["base_edge_color"] == [0.35, 0.35, 0.35]
    assert len(data["base_positions"]) == 12 * 2 * 3


def test_selected_object_edges_go_to_selection_pass():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _Scene([_Obj("Box", cube)], selected=["Box"])
    vp.set_scene(scene)
    vp.set_edge_thickness_by_selection(True)
    vp.set_highlight_edges(True)
    data = vp.get_edge_draw_data()
    assert data["selection_segment_count"] == 12
    assert data["base_segment_count"] == 0
    assert data["highlight_edge_count"] == 12


def test_mixed_selection_splits_passes():
    vp = ViewportWidget()
    a = create_cube(size=2.0, name="A")
    b = create_cube(size=3.0, name="B")
    scene = _Scene([_Obj("A", a), _Obj("B", b)], selected=["A"])
    vp.set_scene(scene)
    vp.set_edge_thickness_by_selection(True)
    data = vp.get_edge_draw_data()
    assert data["selection_segment_count"] == 12
    assert data["base_segment_count"] == 12
    assert data["segment_count"] == 24


def test_paint_gl_multipass_flags_headless():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _Scene([_Obj("Box", cube)], selected=["Box"])
    vp.set_scene(scene)
    vp.set_highlight_edges(True)
    vp.set_edge_thickness_by_selection(True)
    vp.set_mvp_matrix([1] * 16)
    vp.set_base_edge_color(0.4, 0.4, 0.4)
    vp.set_edge_color(0.9, 0.2, 0.1)
    vp._shader_compiled = True
    vp.paintGL()
    status = vp.get_edge_highlight_shader_status()
    prepared = status["last_paint_prepared"]
    assert prepared["multi_pass"] is True
    assert prepared["selection_segment_count"] == 12
    assert prepared.get("draw_attempted") is True
    assert status["base_edge_color"] == [0.4, 0.4, 0.4]
    assert status["edge_color"] == [0.9, 0.2, 0.1]
