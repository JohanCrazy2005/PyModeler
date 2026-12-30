"""Tests that Create and Manufacturing menu actions are wired."""
import pytest

try:
    from PyQt6.QtWidgets import QApplication
    from pymodeler.ui.main_window import MainWindow
    QT_OK = True
except Exception:
    QT_OK = False
    QApplication = None
    MainWindow = None


pytestmark = pytest.mark.skipif(not QT_OK, reason="PyQt6/EGL unavailable")


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_create_menu_has_feature_actions(app):
    win = MainWindow()
    create = None
    for act in win.menuBar().actions():
        if act.text() == "&Create":
            create = act.menu()
            break
    assert create is not None
    texts = [a.text() for a in create.actions() if a.text()]
    assert any("Extrude" in t for t in texts)
    assert any("Revolve" in t for t in texts)
    assert any("Sweep" in t for t in texts)
    win.close()


def test_manufacturing_menu_has_joinery_nesting_shop_drawing_and_multi_setup(app):
    win = MainWindow()
    mfg = None
    for act in win.menuBar().actions():
        if act.text() == "&Manufacturing":
            mfg = act.menu()
            break
    assert mfg is not None
    texts = [a.text() for a in mfg.actions() if a.text()]
    assert any("Joinery" in t for t in texts)
    assert any("Nesting" in t for t in texts)
    assert any("Shop Drawing" in t for t in texts)
    assert any("Multi-Setup" in t for t in texts)
    win.close()
