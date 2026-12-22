"""Tests for the full mesh draw path (materials + residual overlays)."""

from pymodeler.core.mesh import create_cube
from pymodeler.core.toolpath import compute_residual_mesh
from pymodeler.render.viewport import ViewportWidget


class _DummyObj:
    def __init__(self, name, mesh):
        self.name = name
        self.mesh = mesh


class _DummyScene:
    def __init__(self, objects):
        self.objects = objects


def test_draw_batches_consume_materials_and_residuals():
    vp = ViewportWidget()
    cube = create_cube()
    scene = _DummyScene([_DummyObj("PartA", cube)])
    vp.set_scene(scene)
    vp.set_object_material("PartA", color=(0.1, 0.4, 0.9), alpha=0.75)

    residual = compute_residual_mesh(40.0, 25.0, 4.0, 8.0, 5.0)
    vp.set_residual_overlay(residual["mesh"], color=(1.0, 0.2, 0.2), alpha=0.35, name="Rest")

    summary = vp.get_draw_batch_summary()
    assert len(summary) >= 2
    solid = next(b for b in summary if b["kind"] == "solid")
    overlay = next(b for b in summary if b["kind"] == "overlay")
    assert solid["name"] == "PartA"
    assert abs(solid["color"][0] - 0.1) < 1e-6
    assert solid["alpha"] == 0.75
    assert solid["triangle_count"] > 0
    assert overlay["name"] == "Rest"
    assert overlay["alpha"] == 0.35
    assert overlay["triangle_count"] > 0

    # paintGL must not raise without a GL context
    vp.paintGL()
    vp.initializeGL()  # no-op / safe when no context


def test_residual_scene_object_gets_material_for_draw_path():
    """Mirrors MainWindow residual action: overlay + object_material both set."""
    vp = ViewportWidget()
    residual = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    mesh = residual["mesh"]
    assert mesh is not None
    name = "ResidualOverlay"
    scene = _DummyScene([_DummyObj(name, mesh)])
    vp.set_scene(scene)
    color = (1.0, 0.2, 0.2)
    alpha = 0.35
    vp.set_residual_overlay(mesh, color=color, alpha=alpha, name=name)
    vp.set_object_material(name, color=color, alpha=alpha, name="Residual")

    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["kind"] == "solid")
    overlay = next(b for b in summary if b["kind"] == "overlay")
    assert solid["name"] == name
    assert abs(solid["color"][0] - 1.0) < 1e-6
    assert solid["alpha"] == alpha
    assert overlay["name"] == name
    assert overlay["alpha"] == alpha


class _SelectableScene:
    """Minimal scene that supports object selection for draw-path tests."""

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


def test_object_selection_highlights_draw_batch():
    """Selected objects report selected=True and highlight_count == triangle_count."""
    vp = ViewportWidget()
    cube = create_cube()
    obj = _DummyObj("Box", cube)
    scene = _SelectableScene([obj])
    vp.set_scene(scene)

    # Not selected
    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["name"] == "Box")
    assert solid["selected"] is False
    assert solid["highlight_count"] == 0

    # Select it
    scene.select("Box")
    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["name"] == "Box")
    assert solid["selected"] is True
    assert solid["highlight_count"] == solid["triangle_count"]
    assert solid["highlight_count"] > 0

    # paintGL still safe
    vp.paintGL()


def test_face_selection_highlights_only_selected_faces():
    """In face mode only the selected faces contribute to highlight_count."""
    vp = ViewportWidget()
    cube = create_cube()
    # create_cube typically has 6 faces
    obj = _DummyObj("Cube", cube)
    scene = _SelectableScene([obj])
    vp.set_scene(scene)
    vp.set_selection_mode("face")
    vp.selected_face_indices = {0, 2}

    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["name"] == "Cube")
    # Not object-selected, so selected flag is False, but faces are highlighted
    assert solid["selected"] is False
    assert solid["highlight_count"] > 0
    # highlight should be less than full triangle count (only 2 faces)
    assert solid["highlight_count"] < solid["triangle_count"]

    vp.paintGL()
