"""Tests for the stock picker dialog in MainWindow."""

import pytest
from PyQt6.QtWidgets import QApplication

from pymodeler.core import create_cube, create_stock_box
from pymodeler.ui.main_window import MainWindow, StockPickerDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_stock_picker_dialog_lists_and_prepares(qapp):
    stock = create_stock_box(20, 20, 10, name="MyStock")
    machined = create_cube(size=6.0, name="Pocket")
    machined.vertices = [[v[0] + 7, v[1] + 7, v[2]] for v in machined.vertices]

    class Fake:
        def __init__(self, m, n):
            self.mesh = m
            self.name = n

    objs = [Fake(machined, "PocketBody"), Fake(stock, "StockBox")]
    dlg = StockPickerDialog(objs)
    assert dlg.stock_combo.count() == 2
    dlg.stock_combo.setCurrentIndex(0)
    assert "stock" in dlg.stock_combo.currentText().lower()
    for i in range(dlg.machined_list.count()):
        item = dlg.machined_list.item(i)
        if "pocket" in item.text().lower():
            item.setSelected(True)
            break
    dlg._accept()
    assert dlg.result_overlay is not None
    assert dlg.result_overlay["volume"] > 0
    assert dlg.result_overlay["method"] in ("boolean_cut", "aabb_diff")
    assert dlg.result_overlay["residual_color"] == [1.0, 0.6, 0.1]
    dlg.close()


def test_stock_picker_multi_body(qapp):
    stock = create_stock_box(30, 30, 12, name="BigStock")
    m1 = create_cube(size=4.0, name="PocketA")
    m1.vertices = [[v[0] + 5, v[1] + 5, v[2]] for v in m1.vertices]
    m2 = create_cube(size=4.0, name="PocketB")
    m2.vertices = [[v[0] + 18, v[1] + 18, v[2]] for v in m2.vertices]

    class Fake:
        def __init__(self, m, n):
            self.mesh = m
            self.name = n

    objs = [Fake(stock, "StockBox"), Fake(m1, "PocketA"), Fake(m2, "PocketB")]
    dlg = StockPickerDialog(objs)
    dlg.stock_combo.setCurrentIndex(0)
    for i in range(dlg.machined_list.count()):
        item = dlg.machined_list.item(i)
        if "pocket" in item.text().lower():
            item.setSelected(True)
    dlg.color_combo.setCurrentText("Red")
    dlg.alpha_spin.setValue(0.5)
    dlg._accept()
    assert dlg.result_overlay is not None
    assert dlg.result_overlay["volume"] > 0
    assert dlg.result_overlay.get("machined_count", 1) > 1 or "multi" in dlg.result_overlay["method"]
    assert dlg.result_overlay["residual_color"] == [0.9, 0.2, 0.2]
    assert abs(dlg.result_overlay["residual_alpha"] - 0.5) < 1e-6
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


def test_stock_picker_threshold_filters_small(qapp):
    stock = create_stock_box(10, 10, 5, name="TinyStock")
    machined = create_cube(size=1.0, name="TinyPocket")
    class Fake:
        def __init__(self, m, n):
            self.mesh = m
            self.name = n
    objs = [Fake(stock, "Stock"), Fake(machined, "Pocket")]
    dlg = StockPickerDialog(objs)
    dlg.stock_combo.setCurrentIndex(0)
    for i in range(dlg.machined_list.count()):
        if "pocket" in dlg.machined_list.item(i).text().lower():
            dlg.machined_list.item(i).setSelected(True)
    dlg.threshold_spin.setValue(10000.0)  # larger than typical residual
    dlg._accept()
    assert dlg.result_overlay is not None
    assert dlg.result_overlay.get("volume", 1) == 0.0
    assert dlg.result_overlay.get("filtered") is True
    assert "residual_threshold" in dlg.result_overlay
    dlg.close()


def test_stock_picker_color_and_alpha(qapp):
    stock = create_stock_box(20, 20, 10, name="S")
    machined = create_cube(size=5.0, name="M")
    class Fake:
        def __init__(self, m, n):
            self.mesh = m
            self.name = n
    objs = [Fake(stock, "Stock"), Fake(machined, "Mach")]
    dlg = StockPickerDialog(objs)
    dlg.stock_combo.setCurrentIndex(0)
    dlg.machined_list.item(1).setSelected(True)
    dlg.color_combo.setCurrentText("Blue")
    dlg.alpha_spin.setValue(0.7)
    dlg._accept()
    assert dlg.result_overlay["residual_color"] == [0.2, 0.4, 0.9]
    assert abs(dlg.result_overlay["residual_alpha"] - 0.7) < 1e-6
    dlg.close()
