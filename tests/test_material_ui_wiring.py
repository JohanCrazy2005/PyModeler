"""Headless tests for material + residual UI wiring helpers."""

from pymodeler.core.mesh import create_cube
from pymodeler.core.scene import Scene, SceneObject
from pymodeler.core.toolpath import compute_residual_mesh
from pymodeler.render.viewport import ViewportWidget


def test_assign_material_to_named_object():
    vp = ViewportWidget()
    scene = Scene(name="T")
    cube = create_cube()
    obj = SceneObject(name="PartA", mesh=cube)
    scene.add_object(obj)
    scene.select(obj, clear=True)
    vp.set_scene(scene)

    # Simulate View → Assign Material preset "Accent Blue"
    vp.set_object_material("PartA", color=(0.2, 0.45, 0.85), alpha=1.0, name="Accent Blue")
    m = vp.get_object_material("PartA")
    assert m is not None
    assert m["name"] == "Accent Blue"
    assert abs(m["color"][0] - 0.2) < 1e-6

    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["kind"] == "solid")
    assert solid["name"] == "PartA"
    assert abs(solid["color"][2] - 0.85) < 1e-6


def test_residual_overlay_action_wires_draw_path():
    """What show_residual_overlay does: scene object + residual overlay + material."""
    vp = ViewportWidget()
    scene = Scene(name="Main")
    res = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    mesh = res["mesh"]
    assert mesh is not None
    name = "ResidualOverlay"
    obj = SceneObject(name=name, mesh=mesh)
    scene.add_object(obj)
    scene.validate()
    vp.set_scene(scene)
    color = (1.0, 0.2, 0.2)
    alpha = 0.35
    vp.set_residual_overlay(mesh, color=color, alpha=alpha, name=name)
    vp.set_object_material(name, color=color, alpha=alpha, name="Residual")

    state = vp.get_residual_overlay_state()
    assert len(state) == 1
    assert state[0]["alpha"] == alpha
    mat = vp.get_object_material(name)
    assert mat is not None
    assert mat["alpha"] == alpha
    summary = vp.get_draw_batch_summary()
    kinds = {b["kind"] for b in summary}
    assert "solid" in kinds
    assert "overlay" in kinds
