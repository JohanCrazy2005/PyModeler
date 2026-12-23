"""Tests for PreferencesDialog line-width spinboxes."""

import pytest
from PyQt6.QtWidgets import QApplication, QDialog

from pymodeler.ui.main_window import MainWindow, PreferencesDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_preferences_dialog_spinboxes_and_apply(qapp):
    win = MainWindow()
    vp = win.viewport
    assert abs(vp.line_width - 1.0) < 1e-6
    assert abs(vp.highlight_line_width - 2.5) < 1e-6

    dlg = PreferencesDialog(win, line_width=1.0, highlight_line_width=2.5)
    assert abs(dlg.get_line_width() - 1.0) < 1e-6
    assert abs(dlg.get_highlight_line_width() - 2.5) < 1e-6

    # Simulate user changes
    dlg.line_width_spin.setValue(3.0)
    dlg.highlight_width_spin.setValue(6.0)
    assert abs(dlg.get_line_width() - 3.0) < 1e-6
    assert abs(dlg.get_highlight_line_width() - 6.0) < 1e-6

    # Apply via the window method (dialog.exec would block)
    win.viewport.set_line_width(dlg.get_line_width())
    win.viewport.set_highlight_line_width(dlg.get_highlight_line_width())
    assert abs(vp.line_width - 3.0) < 1e-6
    assert abs(vp.highlight_line_width - 6.0) < 1e-6

    summary = vp.get_line_batch_summary()
    assert abs(summary["line_width"] - 3.0) < 1e-6
    assert abs(summary["highlight_line_width"] - 6.0) < 1e-6

    win.close()


def test_preferences_menu_action_exists(qapp):
    win = MainWindow()
    menubar = win.menuBar()
    view_menu = None
    for act in menubar.actions():
        if act.text().replace("&", "") == "View":
            view_menu = act.menu()
            break
    assert view_menu is not None
    texts = [a.text().replace("&", "") for a in view_menu.actions() if a.text()]
    assert any("Preferences" in t for t in texts)
    assert hasattr(win, "_open_preferences")
    win.close()
