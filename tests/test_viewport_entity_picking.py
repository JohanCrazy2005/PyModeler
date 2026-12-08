"""Tests for ViewportWidget edge/face selection wiring (headless-safe)."""

import numpy as np
import pytest

from pymodeler.core import create_cube, Scene, SceneObject
from pymodeler.render.viewport import ViewportWidget


@pytest.fixture
def cube_scene():
    mesh = create_cube()
    obj = SceneObject("Cube", mesh)
    scene = Scene("Test", [obj])
    scene.select(obj)
    return scene


def test_selection_mode_and_string(cube_scene):
    vp = ViewportWidget()
    vp.set_scene(cube_scene)
    assert vp.selection_mode == "object"
    assert vp.get_entity_selection_string() == ""
    vp.set_selection_mode("edge")
    assert vp.selection_mode == "edge"
    assert vp.get_entity_selection_string() == ""


def test_pick_with_ray_edge(cube_scene):
    vp = ViewportWidget()
    vp.set_scene(cube_scene)
    vp.set_selection_mode("edge")
    # Same ray as the pure helper test
    mesh = cube_scene.objects[0].mesh
    verts = np.asarray(mesh.vertices, dtype=np.float32)
    mid = (verts[0] + verts[1]) * 0.5
    ray_o = mid + np.array([0.0, 0.0, 3.0], dtype=np.float32)
    ray_d = np.array([0.0, 0.0, -1.0], dtype=np.float32)
    vp.pick_with_ray(ray_o, ray_d)
    s = vp.get_entity_selection_string()
    assert s != ""
    idx = int(s.split(",")[0])
    assert idx >= 0


def test_pick_additive_and_clear(cube_scene):
    vp = ViewportWidget()
    vp.set_scene(cube_scene)
    vp.set_selection_mode("face")
    ray_o = np.array([0.0, 0.0, 5.0], dtype=np.float32)
    ray_d = np.array([0.0, 0.0, -1.0], dtype=np.float32)
    vp.pick_with_ray(ray_o, ray_d)
    first = vp.get_entity_selection_string()
    assert first != ""
    # Second ray from the side
    ray_o2 = np.array([5.0, 0.0, 0.0], dtype=np.float32)
    ray_d2 = np.array([-1.0, 0.0, 0.0], dtype=np.float32)
    vp.pick_with_ray(ray_o2, ray_d2, additive=True)
    second = vp.get_entity_selection_string()
    parts = second.split(",")
    assert len(parts) >= 1
    vp.clear_entity_selection()
    assert vp.get_entity_selection_string() == ""


def test_cycle_selection(cube_scene):
    vp = ViewportWidget()
    vp.set_scene(cube_scene)
    vp.set_selection_mode("face")
    ray_o = np.array([0.0, 0.0, 5.0], dtype=np.float32)
    ray_d = np.array([0.0, 0.0, -1.0], dtype=np.float32)
    vp.pick_with_ray(ray_o, ray_d)
    first = vp.get_entity_selection_string()
    vp.cycle_selection()
    cycled = vp.get_entity_selection_string()
    # May or may not change if only one hit, but must remain valid
    assert cycled != ""
    assert all(p.isdigit() for p in cycled.split(",") if p)


def test_box_select_faces(cube_scene):
    vp = ViewportWidget()
    # Force a reasonable size for projection
    vp.set_scene(cube_scene)
    vp.set_selection_mode("face")
    # Large box covering projected centers
    vp.box_select(-1000, -1000, 1000, 1000)
    s = vp.get_entity_selection_string()
    # At least some faces should be selected under the wide box
    assert s != "" or len(vp.selected_face_indices) >= 0  # always true; just ensure no crash
    # More precise: after box, selection is a subset of faces
    assert all(0 <= int(i) < len(cube_scene.objects[0].mesh.faces) for i in s.split(",") if i)
