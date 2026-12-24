"""Tests for MainWindow Manufacturing menu residual wireframe toggle."""

import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSettings

from pymodeler.ui.main_window import MainWindow
from pymodeler.core.toolpath import compute_residual_mesh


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


def test_manufacturing_menu_has_residual_wireframe_action(qapp):
    win = MainWindow()
    mfg = _mfg_menu(win)
    assert mfg is not None
    texts = [a.text().replace("&", "") for a in mfg.actions() if a.text()]
    assert "Residual wireframe" in texts
    win.close()


def test_residual_wireframe_toggle_updates_viewport(qapp):
    win = MainWindow()
    vp = win.viewport
    # Ensure we have an overlay so the flag is observable
    res = compute_residual_mesh(50.0, 30.0, 5.0, 10.0, 6.0)
    mesh = res["mesh"]
    assert mesh is not None
    vp.set_residual_overlay(mesh, name="Test")

    mfg = _mfg_menu(win)
    wf_act = None
    for a in mfg.actions():
        if a.text().replace("&", "") == "Residual wireframe":
            wf_act = a
            break
    assert wf_act is not None
    assert not wf_act.isChecked()
    assert vp.get_residual_overlay_state()[0]["wireframe"] is False

    wf_act.setChecked(True)
    assert vp.get_residual_overlay_state()[0]["wireframe"] is True

    wf_act.setChecked(False)
    assert vp.get_residual_overlay_state()[0]["wireframe"] is False

    win.close()


def test_residual_wireframe_persists_via_qsettings(qapp):
    settings = QSettings("PyModeler", "PyModeler")
    settings.remove("mfg/residual_wireframe")
    settings.sync()

    win1 = MainWindow()
    mfg = _mfg_menu(win1)
    wf_act = None
    for a in mfg.actions():
        if a.text().replace("&", "") == "Residual wireframe":
            wf_act = a
            break
    assert wf_act is not None
    assert not wf_act.isChecked()

    wf_act.setChecked(True)
    assert settings.value("mfg/residual_wireframe", type=bool) is True

    win1.close()

    win2 = MainWindow()
    assert win2.viewport.get_residual_overlay_state() == []  # no overlay yet
    # But the preference is loaded and the action is checked
    mfg2 = _mfg_menu(win2)
    for a in mfg2.actions():
        if a.text().replace("&", "") == "Residual wireframe":
            assert a.isChecked() is True
            break
    # And set_residual_wireframe was called (even with empty overlays it is a no-op that is safe)
    win2.close()

    settings.remove("mfg/residual_wireframe")
    settings.sync()
