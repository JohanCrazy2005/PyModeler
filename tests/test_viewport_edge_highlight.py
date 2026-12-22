"""Tests for optional edge highlighting in the line draw path."""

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


def test_line_batches_report_edge_counts():
    vp = ViewportWidget()
    cube = create_cube()
    obj = _DummyObj("Box", cube)
    scene = _SelectableScene([obj])
    vp.set_scene(scene)

    summary = vp.get_line_batch_summary()
    assert len(summary) == 1
    batch = summary[0]
    assert batch["kind"] == "edges"
    assert batch["name"] == "Box"
    assert batch["edge_count"] == 12  # cube has 12 unique edges
    assert batch["highlight_edge_count"] == 0
    assert batch["selected"] is False


def test_edge_highlighting_when_object_selected():
    vp = ViewportWidget()
    cube = create_cube()
    obj = _DummyObj("Box", cube)
    scene = _SelectableScene([obj])
    vp.set_scene(scene)
    vp.highlight_edges = True

    scene.select("Box")
    summary = vp.get_line_batch_summary()
    batch = next(b for b in summary if b["name"] == "Box")
    assert batch["selected"] is True
    assert batch["highlight_edge_count"] == batch["edge_count"]
    assert batch["highlight_edge_count"] > 0


def test_edge_mode_uses_selected_edge_indices():
    vp = ViewportWidget()
    cube = create_cube()
    obj = _DummyObj("Cube", cube)
    scene = _SelectableScene([obj])
    vp.set_scene(scene)
    vp.set_selection_mode("edge")
    vp.selected_edge_indices = {0, 3, 7}
    vp.highlight_edges = True

    summary = vp.get_line_batch_summary()
    batch = next(b for b in summary if b["name"] == "Cube")
    assert batch["highlight_edge_count"] == 3
    assert batch["selected"] is False  # object not selected, only edges


def test_edge_highlighting_can_be_disabled():
    vp = ViewportWidget()
    cube = create_cube()
    obj = _DummyObj("Box", cube)
    scene = _SelectableScene([obj])
    vp.set_scene(scene)
    vp.highlight_edges = False
    scene.select("Box")

    summary = vp.get_line_batch_summary()
    batch = next(b for b in summary if b["name"] == "Box")
    assert batch["highlight_edge_count"] == 0


def test_paintGL_safe_with_edge_highlight():
    vp = ViewportWidget()
    cube = create_cube()
    obj = _DummyObj("Box", cube)
    scene = _SelectableScene([obj])
    vp.set_scene(scene)
    scene.select("Box")
    vp.highlight_edges = True
    # Must not raise
    vp.paintGL()
    vp.initializeGL()
