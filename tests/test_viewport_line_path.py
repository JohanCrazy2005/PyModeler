"""Tests for viewport line-path visual options and edge highlighting polish."""

from pymodeler.core.mesh import create_cube
from pymodeler.render.viewport import ViewportWidget


class _DummyObj:
    def __init__(self, name, mesh):
        self.name = name
        self.mesh = mesh


class _SelectableScene:
    def __init__(self, objects):
        self.objects = objects
        self._selected = set()

    def select(self, name, clear=True):
        if clear:
            self._selected.clear()
        self._selected.add(name)

    def is_selected(self, name):
        return name in self._selected

    def selected_objects(self):
        return [o for o in self.objects if o.name in self._selected]


def test_line_batch_reports_widths_and_screen_space():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _SelectableScene([_DummyObj("Box", cube)])
    vp.set_scene(scene)

    summary = vp.get_line_batch_summary()
    assert summary["edge_count"] > 0
    assert summary["line_width"] == 1.0
    assert summary["screen_space_line_width"] is True
    assert summary["edge_thickness_by_selection"] is True
    assert summary["highlight_edge_count"] == 0

    vp.set_line_width(1.5)
    vp.set_highlight_line_width(3.0)
    vp.set_screen_space_line_width(False)
    summary = vp.get_line_batch_summary()
    assert summary["line_width"] == 1.5
    assert summary["highlight_line_width"] == 3.0
    assert summary["screen_space_line_width"] is False


def test_edge_thickness_by_selection_highlights_selected_object_edges():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _SelectableScene([_DummyObj("Box", cube)])
    vp.set_scene(scene)

    # Not selected
    summary = vp.get_line_batch_summary()
    assert summary["highlight_edge_count"] == 0

    # Select the object → its edges become highlighted (thicker)
    scene.select("Box")
    summary = vp.get_line_batch_summary()
    assert summary["highlight_edge_count"] == summary["edge_count"]
    assert summary["highlight_edge_count"] > 0
    assert summary["highlight_line_width"] > summary["line_width"]


def test_highlight_edges_toggle():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _SelectableScene([_DummyObj("Box", cube)])
    vp.set_scene(scene)
    vp.set_edge_thickness_by_selection(False)  # isolate the toggle

    summary = vp.get_line_batch_summary()
    assert summary["highlight_edge_count"] == 0

    vp.set_highlight_edges(True)
    summary = vp.get_line_batch_summary()
    assert summary["highlight_edge_count"] == summary["edge_count"]
    assert summary["highlight_edges_enabled"] is True


def test_draw_path_still_works_with_line_options():
    """Ensure existing draw-batch contract is unchanged."""
    vp = ViewportWidget()
    cube = create_cube()
    scene = _SelectableScene([_DummyObj("Part", cube)])
    vp.set_scene(scene)
    vp.set_object_material("Part", color=(0.2, 0.5, 0.8), alpha=0.9)

    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["kind"] == "solid")
    assert solid["name"] == "Part"
    assert abs(solid["color"][0] - 0.2) < 1e-6
    assert solid["alpha"] == 0.9
    assert solid["triangle_count"] > 0
    assert solid["selected"] is False

    scene.select("Part")
    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["kind"] == "solid")
    assert solid["selected"] is True
    assert solid["highlight_count"] == solid["triangle_count"]

    # Line summary coexists
    line = vp.get_line_batch_summary()
    assert line["highlight_edge_count"] == line["edge_count"]

    vp.paintGL()
    vp.initializeGL()
