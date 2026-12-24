"""Tests for the edge-highlight shader path in ViewportWidget."""

import pytest

from pymodeler.render.viewport import ViewportWidget


def test_edge_highlight_shader_status_headless():
    vp = ViewportWidget()
    status = vp.get_edge_highlight_shader_status()
    assert status["shader_sources_ready"] is True
    assert "in_position" in status["vertex_shader"]
    assert "edge_color" in status["fragment_shader"]
    assert status["highlight_edges_enabled"] is False
    assert status["line_width"] == 1.0


def test_initialize_gl_does_not_crash_headless():
    vp = ViewportWidget()
    # Must not raise even without a display / GPU
    vp.initializeGL()
    status = vp.get_edge_highlight_shader_status()
    # compiled may be False in headless CI; sources remain ready
    assert status["shader_sources_ready"] is True


def test_paint_gl_prepares_edge_draw_data():
    """paintGL always prepares edge vertex data for the shader path."""
    from pymodeler.core.mesh import create_cube

    vp = ViewportWidget()
    cube = create_cube()

    class _Obj:
        def __init__(self, name, mesh):
            self.name = name
            self.mesh = mesh

    class _Scene:
        def __init__(self, objects):
            self.objects = objects

    scene = _Scene([_Obj("Box", cube)])
    vp.set_scene(scene)
    vp.set_highlight_edges(True)
    vp.paintGL()

    status = vp.get_edge_highlight_shader_status()
    assert "last_paint_prepared" in status
    prepared = status["last_paint_prepared"]
    assert prepared["segment_count"] > 0
    assert prepared["highlight_edges_enabled"] is True
    # cube has 12 unique edges
    assert prepared["segment_count"] == 12


def test_edge_draw_data_respects_selection():
    from pymodeler.core.mesh import create_cube

    vp = ViewportWidget()
    cube = create_cube()

    class _Obj:
        def __init__(self, name, mesh):
            self.name = name
            self.mesh = mesh

    class _Scene:
        def __init__(self, objects):
            self.objects = objects
            self._sel = set()

        def is_selected(self, name):
            return name in self._sel

    obj = _Obj("Box", cube)
    scene = _Scene([obj])
    vp.set_scene(scene)
    vp.set_highlight_edges(False)
    data = vp.get_edge_draw_data()
    assert data["highlight_edge_count"] == 0

    scene._sel.add("Box")
    vp.edge_thickness_by_selection = True
    data = vp.get_edge_draw_data()
    assert data["highlight_edge_count"] == 12
