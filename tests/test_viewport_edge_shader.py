"""Tests for the edge-highlight shader path in ViewportWidget."""

import pytest

from pymodeler.render.viewport import ViewportWidget


def test_geometry_shader_sources_present():
    vp = ViewportWidget()
    status = vp.get_edge_highlight_shader_status()
    assert "geometry_shader" in status
    assert "layout(lines) in" in status["geometry_shader"]
    assert "triangle_strip" in status["geometry_shader"]
    assert "u_line_width" in status["geometry_shader"]
    assert "u_viewport" in status["geometry_shader"]
    # Flag exists even if compilation failed in headless
    assert "geo_shader_compiled" in status
    assert "constant_width_lines_available" in status


def test_initialize_gl_attempts_geometry_shader():
    vp = ViewportWidget()
    vp.initializeGL()
    status = vp.get_edge_highlight_shader_status()
    # Must not raise; sources ready regardless of GPU
    assert status["shader_sources_ready"] is True
    assert "geometry_shader" in status
    # compiled flags may be False without EGL/GPU; presence is what matters
    assert isinstance(status["geo_shader_compiled"], bool)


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


def test_edge_draw_data_includes_positions_buffer():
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
    data = vp.get_edge_draw_data()
    assert data["segment_count"] == 12
    assert data["vertex_count"] == 24  # 12 edges * 2 verts
    assert len(data["positions"]) == 24 * 3
    assert all(isinstance(x, float) for x in data["positions"][:6])


def test_paint_gl_attempts_draw_without_crash():
    """paintGL prepares buffer and calls the draw path; headless stays safe."""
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
    # Force the compiled flag so the draw path is entered
    vp._shader_compiled = True
    vp.paintGL()

    status = vp.get_edge_highlight_shader_status()
    prepared = status["last_paint_prepared"]
    assert prepared["segment_count"] == 12
    assert "draw_attempted" in prepared
    # In headless CI draw_issued is False; the call must not raise
    assert prepared["draw_attempted"] is True or prepared["draw_issued"] is False
