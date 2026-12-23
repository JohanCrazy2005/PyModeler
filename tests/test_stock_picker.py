"""Tests for the stock picker dialog in MainWindow."""

import pytest
from PyQt6.QtWidgets import QApplication

from pymodeler.core import create_cube, create_stock_box
from pymodeler.core.scene import SceneObject
from pymodeler.ui.main_window import MainWindow, StockPickerDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_stock_picker_dialog_lists_and_prepares(qapp):
    stock = create_stock_box(20, 20, 10, name="MyStock")
    machined = create_cube(size=6.0, name="Pocket")
    # Center roughly
    machined.vertices = [[v[0] + 7, v[1] + 7, v[2]] for v in machined.vertices]

    class Fake:
        def __init__(self, m, n):
            self.mesh = m
            self.name = n

    objs = [Fake(machined, "PocketBody"), Fake(stock, "StockBox")]
    dlg = StockPickerDialog(objs)
    assert dlg.stock_combo.count() == 2
    # Prefer stock by name
    dlg.stock_combo.setCurrentIndex(0)
    assert "stock" in dlg.stock_combo.currentText().lower()
    dlg.machined_combo.setCurrentIndex(1)
    dlg._accept()
    assert dlg.result_overlay is not None
    assert dlg.result_overlay["volume"] > 0
    assert dlg.result_overlay["method"] in ("boolean_cut", "aabb_diff")
    dlg.close()


def test_main_window_has_stock_picker_action(qapp):
    win = MainWindow()
    menubar = win.menuBar()
    mfg = None
    for act in menubar.actions():
        if act.text().replace("&", "") == "Manufacturing":
            mfg = act.menu()
            break
    assert mfg is not None
    texts = [a.text().replace("&", "").replace("…", "") for a in mfg.actions() if a.text()]
    assert "Stock Picker" in texts
    win.close()


def test_main_window_still_creates(qapp):
    win = MainWindow()
    assert win.windowTitle() == "PyModeler"
    assert win.scene is not None
    assert len(win.parts) == 1
    assert win.parts[0].name == "Part 1"
    win.close()
