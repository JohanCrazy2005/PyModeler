"""Main window for PyModeler.

Provides the primary application shell: scene, multi-part management,
feature tree + property panel docks, create/assembly/manufacturing menus,
and a stock picker dialog that uses list_stock_mesh_candidates +
prepare_boolean_residual_overlay for residual overlays.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDockWidget,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QSpinBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core import (
    Assembly,
    CommandStack,
    Part,
    Scene,
    SceneObject,
    Sketch,
    Transform,
    create_cube,
)
from pymodeler.core.toolpath import (
    list_stock_mesh_candidates,
    prepare_boolean_residual_overlay,
    prepare_multi_body_residual_overlay,
)
from pymodeler.render.viewport import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel


class ExtrudeDialog(QDialog):
    def __init__(self, default_distance: float = 1.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Extrude")
        layout = QFormLayout(self)
        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 10000.0)
        self.distance_spin.setValue(default_distance)
        layout.addRow("Distance:", self.distance_spin)
        self.axis_combo = QComboBox()
        self.axis_combo.addItems(["Average Normal", "X Axis", "Y Axis", "Z Axis"])
        layout.addRow("Direction:", self.axis_combo)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_distance(self) -> float:
        return self.distance_spin.value()

    def get_direction(self) -> Optional[List[float]]:
        text = self.axis_combo.currentText()
        if text == "X Axis":
            return [1.0, 0.0, 0.0]
        if text == "Y Axis":
            return [0.0, 1.0, 0.0]
        if text == "Z Axis":
            return [0.0, 0.0, 1.0]
        return None
