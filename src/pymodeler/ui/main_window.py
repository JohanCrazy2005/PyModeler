"""Minimal PyQt6 main window and StockPickerDialog for residual visualization.

Full UI is incrementally restored; this version keeps the application runnable
and supports the stock-picker residual workflow used by tests.
"""

from __future__ import annotations

from typing import Any, List, Optional, Sequence

from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QMenuBar,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core import Scene, Part, create_cube
from pymodeler.core.toolpath import (
    list_stock_mesh_candidates,
    prepare_boolean_residual_overlay,
    prepare_multi_body_residual_overlay,
)


class StockPickerDialog(QDialog):
    """Dialog to pick stock + machined meshes and prepare a residual overlay dict."""

    COLORS = {
        "Orange": [1.0, 0.6, 0.1],
        "Red": [0.9, 0.2, 0.2],
        "Blue": [0.2, 0.4, 0.9],
        "Green": [0.2, 0.8, 0.3],
    }

    def __init__(self, objects: Sequence[Any], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Stock Picker — Residual Overlay")
        self.resize(420, 360)
        self.objects = list(objects)
        self.result_overlay: Optional[dict] = None

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.stock_combo = QComboBox()
        cands = list_stock_mesh_candidates(self.objects)
        for c in cands:
            self.stock_combo.addItem(c["name"] or "Unnamed", c["mesh"])
        if not cands:
            self.stock_combo.addItem("(no meshes)", None)
        form.addRow("Stock mesh:", self.stock_combo)

        self.machined_list = QListWidget()
        self.machined_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for c in cands:
            self.machined_list.addItem(c["name"] or "Unnamed")
        form.addRow("Machined (multi-select):", self.machined_list)

        self.color_combo = QComboBox()
        self.color_combo.addItems(list(self.COLORS.keys()))
        form.addRow("Residual color:", self.color_combo)

        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.0, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setValue(0.35)
        form.addRow("Alpha:", self.alpha_spin)

        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.0, 1e9)
        self.threshold_spin.setValue(0.0)
        self.threshold_spin.setToolTip("Hide residual if volume below this threshold")
        form.addRow("Volume threshold:", self.threshold_spin)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self) -> None:
        stock_mesh = self.stock_combo.currentData()
        if stock_mesh is None:
            self.reject()
            return
        selected_names = {item.text() for item in self.machined_list.selectedItems()}
        machined = []
        cands = list_stock_mesh_candidates(self.objects)
        for c in cands:
            if c["name"] in selected_names and c["mesh"] is not stock_mesh:
                machined.append(c["mesh"])
        color = self.COLORS.get(self.color_combo.currentText(), [1.0, 0.6, 0.1])
        alpha = self.alpha_spin.value()
        thresh = self.threshold_spin.value()
        if len(machined) > 1:
            self.result_overlay = prepare_multi_body_residual_overlay(
                stock_mesh, machined, residual_color=color, residual_alpha=alpha, threshold=thresh
            )
        elif machined:
            self.result_overlay = prepare_boolean_residual_overlay(
                stock_mesh, machined[0], residual_color=color, residual_alpha=alpha, threshold=thresh
            )
        else:
            dummy = create_cube(0.01)
            self.result_overlay = prepare_boolean_residual_overlay(
                stock_mesh, dummy, residual_color=color, residual_alpha=alpha, threshold=thresh
            )
        self.accept()


class MainWindow(QMainWindow):
    """Minimal main window that remains runnable and exposes Stock Picker."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(800, 600)
        self.scene = Scene()
        self.parts = [Part(name="Part 1")]
        central = QWidget()
        self.setCentralWidget(central)
        self._build_menus()

    def _build_menus(self) -> None:
        menubar = self.menuBar()
        mfg = menubar.addMenu("&Manufacturing")
        stock_act = mfg.addAction("Stock Picker…")
        stock_act.triggered.connect(self._open_stock_picker)
        mfg.addSeparator()
        mfg.addAction("Toolpath Preview…")

    def _open_stock_picker(self) -> None:
        objs = list(getattr(self.scene, "objects", []) or [])
        dlg = StockPickerDialog(objs, self)
        dlg.exec()


def run_app() -> None:
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
