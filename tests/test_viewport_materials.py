"""Tests for viewport material assignment (headless-safe)."""

from pymodeler.core.mesh import create_cube
from pymodeler.render.viewport import ViewportWidget, hex_to_rgb, ViewportMaterial


def test_hex_to_rgb():
    assert hex_to_rgb("#ff0000") == (1.0, 0.0, 0.0)
    assert hex_to_rgb("#00ff00") == (0.0, 1.0, 0.0)
    assert hex_to_rgb("#0000ff") == (0.0, 0.0, 1.0)
    assert hex_to_rgb("fff") == (1.0, 1.0, 1.0)
    assert hex_to_rgb("#abc")[0] == int("aa", 16) / 255.0
    assert hex_to_rgb("not-a-color") == (1.0, 1.0, 1.0)
    assert hex_to_rgb("") == (1.0, 1.0, 1.0)


def test_viewport_material_from_dict():
    mat = {"name": "Oak", "color": "#d4b896", "thickness": 18.0}
    vm = ViewportMaterial.from_material_dict(mat)
    assert vm.name == "Oak"
    assert abs(vm.color[0] - 0xD4 / 255.0) < 1e-4
    assert vm.alpha == 1.0
    d = vm.to_dict()
    assert d["name"] == "Oak"
    assert len(d["color"]) == 3


def test_set_object_material_explicit():
    vp = ViewportWidget()
    vp.set_object_material("Part1", color=(0.2, 0.5, 0.8), alpha=0.9, name="Blue")
    m = vp.get_object_material("Part1")
    assert m is not None
    assert m["name"] == "Blue"
    assert abs(m["color"][0] - 0.2) < 1e-6
    assert m["alpha"] == 0.9

    # Clamp alpha
    vp.set_object_material("Part1", color=(1, 0, 0), alpha=2.0)
    assert vp.get_object_material("Part1")["alpha"] == 1.0


def test_set_object_material_from_schema():
    vp = ViewportWidget()
    mat_dict = {"name": "Baltic Birch", "color": "#d4b896", "category": "wood"}
    vp.set_object_material("Cabinet", material=mat_dict, alpha=0.85)
    m = vp.get_object_material("Cabinet")
    assert m["name"] == "Baltic Birch"
    assert abs(m["color"][0] - 0xD4 / 255.0) < 1e-4
    assert m["alpha"] == 0.85

    all_m = vp.get_all_object_materials()
    assert "Cabinet" in all_m

    vp.clear_object_materials()
    assert vp.get_object_material("Cabinet") is None
    assert vp.get_all_object_materials() == {}


def test_residual_still_works_with_materials():
    """Ensure residual overlay path is unaffected by material additions."""
    from pymodeler.core.toolpath import compute_residual_mesh
    vp = ViewportWidget()
    res = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    mesh = res["mesh"]
    vp.set_residual_overlay(mesh, color=(1.0, 0.3, 0.3), alpha=0.4)
    state = vp.get_residual_overlay_state()
    assert len(state) == 1
    assert state[0]["alpha"] == 0.4
