"""Tests for viewport lighting presets (Phase 3 polish)."""

from pymodeler.render.viewport import ViewportWidget, LIGHTING_PRESETS


def test_default_lighting_preset():
    vp = ViewportWidget()
    info = vp.get_lighting_info()
    assert info["preset"] == "neutral"
    assert "ambient" in info
    assert "diffuse" in info
    assert len(info["light_dir"]) == 3


def test_set_lighting_preset_studio():
    vp = ViewportWidget()
    vp.set_lighting_preset("studio")
    info = vp.get_lighting_info()
    assert info["preset"] == "studio"
    assert info["ambient"] == LIGHTING_PRESETS["studio"]["ambient"]


def test_unknown_preset_ignored():
    vp = ViewportWidget()
    vp.set_lighting_preset("does-not-exist")
    assert vp.lighting_preset == "neutral"


def test_lighting_appears_in_draw_batches():
    from pymodeler.core.mesh import create_cube

    class _Obj:
        def __init__(self, name, mesh):
            self.name = name
            self.mesh = mesh

    class _Scene:
        def __init__(self, objects):
            self.objects = objects

    vp = ViewportWidget()
    vp.set_scene(_Scene([_Obj("Box", create_cube())]))
    vp.set_lighting_preset("outdoor")
    summary = vp.get_draw_batch_summary()
    assert summary
    assert summary[0]["lighting"]["preset"] == "outdoor"
