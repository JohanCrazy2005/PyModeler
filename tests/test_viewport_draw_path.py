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
