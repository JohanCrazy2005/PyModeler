"""Tests for material UI presets helper."""

import importlib.util
from pathlib import Path

from pymodeler.core.mesh import create_cube
from pymodeler.core.scene import Scene, SceneObject
from pymodeler.render.viewport import ViewportWidget

# Load material_ui without importing pymodeler.ui package (avoids Qt at collect time)
_spec = importlib.util.spec_from_file_location(
    "material_ui",
    Path(__file__).resolve().parents[1] / "src" / "pymodeler" / "ui" / "material_ui.py",
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
MATERIAL_PRESETS = _mod.MATERIAL_PRESETS
apply_preset_material = _mod.apply_preset_material
list_material_presets = _mod.list_material_presets


def test_list_presets():
    names = list_material_presets()
    assert "Gray" in names
    assert "Residual Red" in names
    assert len(names) == len(MATERIAL_PRESETS)


def test_apply_preset_material():
    vp = ViewportWidget()
    scene = Scene(name="T")
    obj = SceneObject(name="PartA", mesh=create_cube())
    scene.add_object(obj)
    vp.set_scene(scene)

    m = apply_preset_material(vp, "PartA", "Accent Blue")
    assert m is not None
    assert m["name"] == "Accent Blue"
    assert abs(m["color"][0] - 0.2) < 1e-6

    assert apply_preset_material(vp, "PartA", "NoSuch") is None

    summary = vp.get_draw_batch_summary()
    solid = next(b for b in summary if b["kind"] == "solid")
    assert solid["name"] == "PartA"
    assert abs(solid["color"][2] - 0.85) < 1e-6
