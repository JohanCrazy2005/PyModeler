"""Tests for MainWindow Manufacturing menu residual-wireframe toggle."""

import pytest
from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication

from pymodeler.core.toolpath import compute_residual_mesh
from pymodeler.ui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def _mfg_menu(win: MainWindow):
    menubar = win.menuBar()
    for act in menubar.actions():
        if act.text().replace("&", "") == "Manufacturing":
            return act.menu()
    return None


def _find_residual_wf_action(win: MainWindow):
    mfg = _mfg_menu(win)
    assert mfg is not None
    for a in mfg.actions():
        if a.text().replace("&", "") == "Residual wireframe":
            return a
    return None


def test_manufacturing_menu_has_residual_wireframe_action(qapp):
    win = MainWindow()
    act = _find_residual_wf_action(win)
    assert act is not None
    assert act.isCheckable()
    assert act.isChecked() is False  # default off
    win.close()


def test_toggle_residual_wireframe_updates_viewport_and_overlays(qapp):
    win = MainWindow()
    vp = win.viewport
    act = _find_residual_wf_action(win)
    assert act is not None

    # Seed an overlay
    res = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    mesh = res["mesh"]
    assert mesh is not None
    vp.set_residual_overlay(mesh, name="RestResidual", volume=float(res.get("volume_estimate", 0)))

    state = vp.get_residual_overlay_state()
    assert len(state) == 1
    assert state[0]["wireframe"] is False

    # Toggle on via menu action
    act.setChecked(True)
    assert vp.residual_wireframe_pref is True
    assert vp.get_residual_overlay_state()[0]["wireframe"] is True

    batches = vp.get_draw_batch_summary()
    overlays = [b for b in batches if b["kind"] == "overlay"]
    assert overlays and overlays[0]["wireframe"] is True

    # Toggle off
    act.setChecked(False)
    assert vp.residual_wireframe_pref is False
    assert vp.get_residual_overlay_state()[0]["wireframe"] is False

    win.close()


def test_new_overlay_inherits_wireframe_preference(qapp):
    win = MainWindow()
    vp = win.viewport
    act = _find_residual_wf_action(win)
    act.setChecked(True)
    assert vp.residual_wireframe_pref is True

    res = compute_residual_mesh(40.0, 20.0, 4.0, 8.0, 4.0)
    mesh = res["mesh"]
    assert mesh is not None
    # Do not pass wireframe — should inherit pref
    vp.add_residual_overlay(mesh, name="Inherited")
    state = vp.get_residual_overlay_state()
    assert state[-1]["wireframe"] is True

    # Explicit override still works
    vp.add_residual_overlay(mesh, name="ExplicitOff", wireframe=False)
    state2 = vp.get_residual_overlay_state()
    assert state2[-1]["wireframe"] is False

    win.close()


def test_residual_wireframe_preference_persists(qapp):
    settings = QSettings("PyModeler", "PyModeler")
    settings.remove("mfg/residual_wireframe")
    settings.sync()

    win1 = MainWindow()
    act1 = _find_residual_wf_action(win1)
    assert act1 is not None
    assert act1.isChecked() is False
    act1.setChecked(True)
    assert settings.value("mfg/residual_wireframe", type=bool) is True
    win1.close()

    win2 = MainWindow()
    act2 = _find_residual_wf_action(win2)
    assert act2 is not None
    assert act2.isChecked() is True
    assert win2.viewport.residual_wireframe_pref is True
    win2.close()

    # Cleanup
    settings.remove("mfg/residual_wireframe")
    settings.sync()
