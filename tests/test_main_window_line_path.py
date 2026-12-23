"""Tests for MainWindow View menu wiring of line-path visual options."""

import pytest
from PyQt6.QtWidgets import QApplication

from pymodeler.ui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def _view_menu(win: MainWindow):
    menubar = win.menuBar()
    for act in menubar.actions():
        if act.text().replace("&", "") == "View":
            return act.menu()
    return None


def test_view_menu_has_line_path_actions(qapp):
    win = MainWindow()
    view = _view_menu(win)
    assert view is not None
    texts = [a.text().replace("&", "") for a in view.actions() if a.text()]
    assert "Screen-space line width" in texts
    assert "Edge thickness by selection" in texts
    assert "Highlight edges" in texts
    assert any("base line width" in t.lower() for t in texts)
    assert any("highlight line width" in t.lower() for t in texts)
    win.close()


def test_toggle_screen_space_and_edge_thickness(qapp):
    win = MainWindow()
    vp = win.viewport
    # Defaults from ViewportWidget
    assert vp.screen_space_line_width is True
    assert vp.edge_thickness_by_selection is True
    assert vp.highlight_edges is False

    # Find and toggle the checkable actions
    view = _view_menu(win)
    screen_act = None
    edge_act = None
    hi_act = None
    for a in view.actions():
        t = a.text().replace("&", "")
        if t == "Screen-space line width":
            screen_act = a
        elif t == "Edge thickness by selection":
            edge_act = a
        elif t == "Highlight edges":
            hi_act = a

    assert screen_act is not None and screen_act.isChecked()
    assert edge_act is not None and edge_act.isChecked()
    assert hi_act is not None and not hi_act.isChecked()

    screen_act.setChecked(False)
    assert vp.screen_space_line_width is False
    summary = vp.get_line_batch_summary()
    assert summary["screen_space_line_width"] is False

    edge_act.setChecked(False)
    assert vp.edge_thickness_by_selection is False
    summary = vp.get_line_batch_summary()
    assert summary["edge_thickness_by_selection"] is False

    hi_act.setChecked(True)
    assert vp.highlight_edges is True
    summary = vp.get_line_batch_summary()
    assert summary["highlight_edges_enabled"] is True

    # Restore
    screen_act.setChecked(True)
    edge_act.setChecked(True)
    hi_act.setChecked(False)
    assert vp.screen_space_line_width is True
    assert vp.edge_thickness_by_selection is True
    assert vp.highlight_edges is False

    win.close()


def test_set_line_widths_via_actions_do_not_crash(qapp):
    """Calling the setter methods (as the menu would) updates the viewport."""
    win = MainWindow()
    vp = win.viewport
    # Direct call of the slot methods (dialog would block in headless)
    win.viewport.set_line_width(2.0)
    win.viewport.set_highlight_line_width(4.0)
    summary = vp.get_line_batch_summary()
    assert summary["line_width"] == 2.0
    assert summary["highlight_line_width"] == 4.0
    # Menu methods exist and are bound
    assert hasattr(win, "_set_base_line_width")
    assert hasattr(win, "_set_highlight_line_width")
    win.close()
