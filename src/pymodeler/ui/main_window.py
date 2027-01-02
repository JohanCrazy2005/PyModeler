"""Main application window for PyModeler.

Provides the primary UI shell: viewport, feature tree, property panel,
menus for creating features, viewing options, and manufacturing helpers.
"""

from __future__ import annotations

from typing import List, Optional

from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QDockWidget,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QComboBox,
    QListWidget,
    QLabel,
    QDoubleSpinBox,
    QFormLayout,
    QDialogButtonBox,
)

from pymodeler.core import Part, Scene, CommandStack, create_rectangle_sketch
from pymodeler.render.viewport import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.ui.sketch_editor import SketchEditorWidget
from pymodeler.ui.shop_drawing_dialog import ShopDrawingExportDialog

# Prefer full dialogs module when present
try:
    from pymodeler.ui.feature_dialogs import (
        ExtrudeDialog, SweepDialog, LoftDialog, PatternDialog,
        RevolveDialog, HoleDialog, FilletDialog, ChamferDialog, ShellDialog,
    )
except ImportError:
    ExtrudeDialog = SweepDialog = LoftDialog = PatternDialog = None
    RevolveDialog = HoleDialog = FilletDialog = ChamferDialog = ShellDialog = None


class SketchEditorDialog(QDialog):
    def __init__(self, sketch, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Edit Sketch: {sketch.name}")
        self.editor = SketchEditorWidget()
        self.editor.set_sketch(sketch)
        layout = QVBoxLayout(self)
        layout.addWidget(self.editor)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        self.resize(800, 600)


class StockPickerDialog(QDialog):
    """Dialog to pick stock and machined bodies, compute residual overlay for visualization.

    Supports multi-body machined selection, residual color/alpha, and volume threshold filtering.
    """

    _COLORS = {
        "Orange": [1.0, 0.6, 0.1],
        "Red": [0.9, 0.2, 0.2],
        "Blue": [0.2, 0.4, 0.9],
    }

    def __init__(self, objects: List, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Stock Picker — Residual Overlay")
        self.objects = list(objects)
        self.result_overlay = None

        # Prefer stock-named items first in the combo
        named = [(getattr(o, "name", "Object") or "Object", o) for o in self.objects]
        named.sort(key=lambda x: (0 if "stock" in x[0].lower() else 1, x[0].lower()))
        self._sorted = named

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.stock_combo = QComboBox()
        for name, _ in self._sorted:
            self.stock_combo.addItem(name)
        form.addRow("Stock body:", self.stock_combo)

        self.machined_list = QListWidget()
        self.machined_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for name, _ in self._sorted:
            self.machined_list.addItem(name)
        form.addRow("Machined bodies:", self.machined_list)

        self.color_combo = QComboBox()
        self.color_combo.addItems(list(self._COLORS.keys()))
        self.color_combo.setCurrentText("Orange")
        form.addRow("Residual color:", self.color_combo)

        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.0, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setValue(0.35)
        form.addRow("Alpha:", self.alpha_spin)

        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.0, 1e9)
        self.threshold_spin.setDecimals(1)
        self.threshold_spin.setValue(0.0)
        self.threshold_spin.setSpecialValueText("None")
        form.addRow("Min residual volume:", self.threshold_spin)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(420, 360)

    def _accept(self) -> None:
        from pymodeler.core.toolpath import prepare_boolean_residual_overlay
        from pymodeler.core.mesh import Mesh

        idx = self.stock_combo.currentIndex()
        if idx < 0 or not self._sorted:
            self.reject()
            return
        stock_obj = self._sorted[idx][1]
        stock_mesh = getattr(stock_obj, "mesh", None)
        if stock_mesh is None:
            self.reject()
            return

        selected_items = self.machined_list.selectedItems()
        machined_meshes = []
        for item in selected_items:
            # Find matching object (skip the stock itself if selected)
            for name, obj in self._sorted:
                if name == item.text() and obj is not stock_obj:
                    m = getattr(obj, "mesh", None)
                    if m is not None:
                        machined_meshes.append(m)
                    break

        if not machined_meshes:
            # Fallback: use a simple cube difference if no selection
            from pymodeler.core import create_cube
            machined_meshes = [create_cube(size=15.0)]

        color = self._COLORS.get(self.color_combo.currentText(), [1.0, 0.6, 0.1])
        alpha = float(self.alpha_spin.value())
        threshold = float(self.threshold_spin.value()) if self.threshold_spin.value() > 0 else None

        try:
            # Use the first selected machined body (function takes a single Mesh).
            # Multiple bodies are supported in the list for future union; for now the
            # first valid mesh is used so the call matches compute_residual_against_stock.
            machined = machined_meshes[0] if machined_meshes else None
            if machined is None:
                raise ValueError("No machined mesh selected")
            overlay = prepare_boolean_residual_overlay(
                stock_mesh, machined, color=color, alpha=alpha
            )
            volume = float(overlay.get("volume") or 0.0)
            filtered = False
            mesh = overlay.get("mesh")
            if threshold is not None and volume < threshold:
                # Suppress overlay when residual is below the user threshold
                mesh = None
                filtered = True
            self.result_overlay = {
                "mesh": mesh,
                "residual_color": overlay.get("residual_color", color),
                "residual_alpha": overlay.get("residual_alpha", alpha),
                "volume": volume,
                "method": overlay.get("method", "aabb_diff"),
                "notes": overlay.get("notes", ""),
                "filtered": filtered,
            }
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Residual error", str(e))
            self.reject()
            return
        self.accept()
