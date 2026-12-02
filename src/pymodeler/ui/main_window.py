"""Main application window for PyModeler.

Provides the primary UI: viewport, feature tree, parts list, assembly/manufacturing
actions, and parametric-intent transform handling.
"""

from __future__ import annotations

from typing import Optional, List

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core import (
    Assembly,
    CommandStack,
    ExtrudeMeshCommand,
    Part,
    Scene,
    SceneObject,
    Transform,
    create_cube,
)
from pymodeler.core.cutlist import generate_cut_list, cut_list_to_text
from pymodeler.core.nesting import NestingJob, nesting_job_from_parts
from pymodeler.core.parametric_transform import (
    apply_rotation_to_part_sketch_planes,
    apply_scale_to_part_sketches,
    apply_translation_to_part_sketches,
)
from pymodeler.core.sketch import Sketch
from pymodeler.core.features_more import SweepFeature, LoftFeature, PatternFeature
from pymodeler.render import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.ui.nesting_preview import show_nesting_preview
from pymodeler.ui.toolpath_preview import show_toolpath_preview
from pymodeler.core.toolpath import ToolpathJob


class ExtrudeDialog(QDialog):
    """Simple dialog for extrude distance and direction."""

    def __init__(self, default_distance: float = 1.0, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Extrude")
        layout = QFormLayout(self)

        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 1000.0)
        self.distance_spin.setValue(default_distance)
        self.distance_spin.setSingleStep(0.1)
        layout.addRow("Distance:", self.distance_spin)

        self.axis_combo = QComboBox()
        self.axis_combo.addItems(["Average Normal", "X Axis", "Y Axis", "Z Axis"])
        layout.addRow("Direction:", self.axis_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_distance(self) -> float:
        return float(self.distance_spin.value())

    def get_direction(self) -> Optional[List[float]]:
        text = self.axis_combo.currentText()
        if text == "X Axis":
            return [1.0, 0.0, 0.0]
        if text == "Y Axis":
            return [0.0, 1.0, 0.0]
        if text == "Z Axis":
            return [0.0, 0.0, 1.0]
        return None  # Average Normal


class SweepDialog(QDialog):
    """Dialog for creating a Sweep feature."""

    def __init__(self, sketch_ids: List[str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Sweep")
        layout = QFormLayout(self)

        self.sketch_combo = QComboBox()
        self.sketch_combo.addItems(sketch_ids or ["(create default)"])
        layout.addRow("Profile Sketch:", self.sketch_combo)

        self.path_type_combo = QComboBox()
        self.path_type_combo.addItems(["polyline", "arc"])
        layout.addRow("Path Type:", self.path_type_combo)

        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 1000.0)
        self.distance_spin.setValue(10.0)
        self.distance_spin.setSingleStep(1.0)
        layout.addRow("Distance (polyline):", self.distance_spin)

        self.arc_radius_spin = QDoubleSpinBox()
        self.arc_radius_spin.setRange(0.1, 1000.0)
        self.arc_radius_spin.setValue(5.0)
        layout.addRow("Arc Radius:", self.arc_radius_spin)

        self.arc_sweep_spin = QDoubleSpinBox()
        self.arc_sweep_spin.setRange(-360.0, 360.0)
        self.arc_sweep_spin.setValue(90.0)
        layout.addRow("Arc Sweep Angle:", self.arc_sweep_spin)

        self.twist_spin = QDoubleSpinBox()
        self.twist_spin.setRange(-360.0, 360.0)
        self.twist_spin.setValue(0.0)
        layout.addRow("Twist (deg):", self.twist_spin)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        layout.addRow("Operation:", self.operation_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> dict:
        return {
            "sketch_id": self.sketch_combo.currentText(),
            "path_type": self.path_type_combo.currentText(),
            "distance": self.distance_spin.value(),
            "arc_radius": self.arc_radius_spin.value(),
            "arc_sweep_angle": self.arc_sweep_spin.value(),
            "twist": self.twist_spin.value(),
            "operation": self.operation_combo.currentText(),
        }


class LoftDialog(QDialog):
    """Dialog for creating a Loft feature."""

    def __init__(self, sketch_ids: List[str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Loft")
        layout = QFormLayout(self)

        self.sketch1_combo = QComboBox()
        self.sketch1_combo.addItems(sketch_ids or ["(create default)"])
        layout.addRow("Sketch 1:", self.sketch1_combo)

        self.sketch2_combo = QComboBox()
        self.sketch2_combo.addItems(sketch_ids or ["(create default)"])
        layout.addRow("Sketch 2:", self.sketch2_combo)

        self.sections_spin = QSpinBox()
        self.sections_spin.setRange(1, 32)
        self.sections_spin.setValue(1)
        layout.addRow("Sections:", self.sections_spin)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        layout.addRow("Operation:", self.operation_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> dict:
        return {
            "sketch1": self.sketch1_combo.currentText(),
            "sketch2": self.sketch2_combo.currentText(),
            "sections": self.sections_spin.value(),
            "operation": self.operation_combo.currentText(),
        }


class PatternDialog(QDialog):
    """Dialog for creating a Pattern feature."""

    def __init__(self, feature_ids: List[str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pattern")
        layout = QFormLayout(self)

        self.source_combo = QComboBox()
        self.source_combo.addItems(feature_ids or ["(none)"])
        layout.addRow("Source Feature:", self.source_combo)

        self.pattern_type_combo = QComboBox()
        self.pattern_type_combo.addItems(["linear", "circular"])
        layout.addRow("Type:", self.pattern_type_combo)

        self.count_spin = QSpinBox()
        self.count_spin.setRange(2, 64)
        self.count_spin.setValue(3)
        layout.addRow("Count:", self.count_spin)

        self.spacing_spin = QDoubleSpinBox()
        self.spacing_spin.setRange(0.1, 1000.0)
        self.spacing_spin.setValue(10.0)
        layout.addRow("Spacing / Angle:", self.spacing_spin)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        layout.addRow("Operation:", self.operation_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> dict:
        return {
            "source_feature_id": self.source_combo.currentText(),
            "pattern_type": self.pattern_type_combo.currentText(),
            "count": self.count_spin.value(),
            "spacing": self.spacing_spin.value(),
            "operation": self.operation_combo.currentText(),
        }
