"""Tests for deeper residual visualization: volume labels and wireframe overlays."""

from pymodeler.core.toolpath import compute_residual_mesh
from pymodeler.render.viewport import ViewportWidget


def test_residual_volume_label_and_wireframe():
    vp = ViewportWidget()
    res = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    mesh = res["mesh"]
    assert mesh is not None
    vol = float(res.get("volume_estimate", 0.0))

    vp.set_residual_overlay(
        mesh,
        color=(1.0, 0.5, 0.1),
        alpha=0.4,
        name="RestResidual",
        volume=vol,
        wireframe=True,
    )

    state = vp.get_residual_overlay_state()
    assert len(state) == 1
    assert state[0]["name"] == "RestResidual"
    assert state[0]["wireframe"] is True
    assert state[0]["volume"] == vol
    assert "volume_label" in state[0]
    assert state[0]["volume_label"]  # non-empty

    # Explicit label update
    vp.set_residual_volume_label(1234.5)
    state2 = vp.get_residual_overlay_state()
    assert state2[0]["volume"] == 1234.5
    assert "1.23k" in state2[0]["volume_label"] or "1234" in state2[0]["volume_label"]

    # Wireframe toggle
    vp.set_residual_wireframe(False)
    assert vp.get_residual_overlay_state()[0]["wireframe"] is False

    # Draw-batch summary carries the extras
    batches = vp.get_draw_batch_summary()
    overlays = [b for b in batches if b["kind"] == "overlay"]
    assert len(overlays) == 1
    assert overlays[0]["volume"] == 1234.5
    assert overlays[0]["wireframe"] is False
    assert "volume_label" in overlays[0]


def test_residual_alpha_still_clamped_with_new_fields():
    vp = ViewportWidget()
    res = compute_residual_mesh(40.0, 20.0, 4.0, 8.0, 4.0)
    mesh = res["mesh"]
    vp.set_residual_overlay(mesh, alpha=2.0, volume=100.0)
    assert vp.get_residual_overlay_state()[0]["alpha"] == 1.0
    vp.set_residual_overlay(mesh, alpha=-0.5)
    assert vp.get_residual_overlay_state()[0]["alpha"] == 0.0
