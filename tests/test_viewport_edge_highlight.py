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
