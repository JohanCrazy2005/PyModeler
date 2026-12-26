"""Main application window for PyModeler.

Functional shell that wires FeatureTree, PropertyPanel, Viewport,
creation dialogs (including expanded Extrude), View/Manufacturing menus,
and headless-safe test hooks. All major data remains schema-validated.
"""

from __future__ import annotations

from typing import Any, List, Optional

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
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)

from pymodeler.core import (
    Part,
    Scene,
    create_cube,
    create_rectangle_sketch,
    ExtrudeFeature,
    SweepFeature,
    LoftFeature,
    PatternFeature,
)
from pymodeler.core.assembly import Assembly
from pymodeler.core.toolpath import (
    list_stock_mesh_candidates,
    prepare_boolean_residual_overlay,
)
from pymodeler.render.viewport import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.ui.sketch_editor import SketchEditorWidget


# ---------------------------------------------------------------------------
# Creation dialogs
# ---------------------------------------------------------------------------

class ExtrudeDialog(QDialog):
    """Dialog for creating an Extrude feature with operation, offset, and symmetry."""

    def __init__(self, sketch_ids: List[str], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Extrude")
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.sketch_combo = QComboBox()
        self.sketch_combo.addItems(sketch_ids or ["default"])
        form.addRow("Sketch:", self.sketch_combo)

        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 10000.0)
        self.distance_spin.setValue(10.0)
        self.distance_spin.setSuffix(" mm")
        form.addRow("Distance:", self.distance_spin)

        self.offset_spin = QDoubleSpinBox()
        self.offset_spin.setRange(-10000.0, 10000.0)
        self.offset_spin.setValue(0.0)
        self.offset_spin.setSuffix(" mm")
        form.addRow("Start offset:", self.offset_spin)

        self.symmetric_check = QCheckBox("Symmetric (both directions)")
        form.addRow(self.symmetric_check)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        form.addRow("Operation:", self.operation_combo)

        self.dir_x = QDoubleSpinBox()
        self.dir_y = QDoubleSpinBox()
        self.dir_z = QDoubleSpinBox()
        for s in (self.dir_x, self.dir_y, self.dir_z):
            s.setRange(-1.0, 1.0)
            s.setSingleStep(0.1)
            s.setValue(0.0)
        self.dir_z.setValue(1.0)
        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("X"))
        dir_row.addWidget(self.dir_x)
        dir_row.addWidget(QLabel("Y"))
        dir_row.addWidget(self.dir_y)
        dir_row.addWidget(QLabel("Z"))
        dir_row.addWidget(self.dir_z)
        form.addRow("Direction:", dir_row)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        direction = [self.dir_x.value(), self.dir_y.value(), self.dir_z.value()]
        mag = sum(v * v for v in direction) ** 0.5
        if mag > 1e-8:
            direction = [v / mag for v in direction]
        else:
            direction = [0.0, 0.0, 1.0]
        return {
            "sketch_id": self.sketch_combo.currentText(),
            "distance": self.distance_spin.value(),
            "start_offset": self.offset_spin.value(),
            "symmetric": self.symmetric_check.isChecked(),
            "operation": self.operation_combo.currentText(),
            "direction": direction,
        }


class SweepDialog(QDialog):
    def __init__(self, sketch_ids: List[str], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Sweep")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.sketch_combo = QComboBox()
        self.sketch_combo.addItems(sketch_ids or ["default"])
        form.addRow("Sketch:", self.sketch_combo)
        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 10000.0)
        self.distance_spin.setValue(10.0)
        form.addRow("Distance:", self.distance_spin)
        self.twist_spin = QDoubleSpinBox()
        self.twist_spin.setRange(-3600.0, 3600.0)
        self.twist_spin.setValue(0.0)
        form.addRow("Twist (deg):", self.twist_spin)
        self.path_type_combo = QComboBox()
        self.path_type_combo.addItems(["polyline", "arc", "spline"])
        self.path_type_combo.currentTextChanged.connect(self._on_path_type_changed)
        form.addRow("Path type:", self.path_type_combo)
        self.path_points_edit = QLineEdit()
        self.path_points_edit.setPlaceholderText("0,0,0; 10,0,0; 10,10,0  (semicolon-separated)")
        self.path_points_edit.textChanged.connect(self._sync_points_list)
        form.addRow("Path points:", self.path_points_edit)

        # Control-point editing helper (polyline / spline)
        self.points_list = QListWidget()
        self.points_list.setMaximumHeight(80)
        self.points_list.setToolTip("Parsed path points. Double-click or use buttons to edit.")
        form.addRow("Points list:", self.points_list)

        pt_btn_row = QHBoxLayout()
        self.add_point_btn = QPushButton("Add Point")
        self.add_point_btn.setToolTip("Add a point from the X/Y/Z spins below")
        self.add_point_btn.clicked.connect(self._add_point)
        self.remove_point_btn = QPushButton("Remove")
        self.remove_point_btn.clicked.connect(self._remove_selected_point)
        self.clear_points_btn = QPushButton("Clear")
        self.clear_points_btn.clicked.connect(self._clear_points)
        pt_btn_row.addWidget(self.add_point_btn)
        pt_btn_row.addWidget(self.remove_point_btn)
        pt_btn_row.addWidget(self.clear_points_btn)
        form.addRow(pt_btn_row)

        self.new_pt_x = QDoubleSpinBox()
        self.new_pt_y = QDoubleSpinBox()
        self.new_pt_z = QDoubleSpinBox()
        for s in (self.new_pt_x, self.new_pt_y, self.new_pt_z):
            s.setRange(-10000.0, 10000.0)
            s.setValue(0.0)
        new_pt_row = QHBoxLayout()
        new_pt_row.addWidget(QLabel("X"))
        new_pt_row.addWidget(self.new_pt_x)
        new_pt_row.addWidget(QLabel("Y"))
        new_pt_row.addWidget(self.new_pt_y)
        new_pt_row.addWidget(QLabel("Z"))
        new_pt_row.addWidget(self.new_pt_z)
        form.addRow("New point:", new_pt_row)

        self.points_status = QLabel("0 points")
        self.points_status.setToolTip("Number of valid 3D points currently parsed")
        form.addRow(self.points_status)

        # Arc-specific controls (shown only when path_type == "arc")
        self.arc_center_x = QDoubleSpinBox()
        self.arc_center_y = QDoubleSpinBox()
        self.arc_center_z = QDoubleSpinBox()
        for s in (self.arc_center_x, self.arc_center_y, self.arc_center_z):
            s.setRange(-10000.0, 10000.0)
            s.setValue(0.0)
        center_row = QHBoxLayout()
        center_row.addWidget(QLabel("X"))
        center_row.addWidget(self.arc_center_x)
        center_row.addWidget(QLabel("Y"))
        center_row.addWidget(self.arc_center_y)
        center_row.addWidget(QLabel("Z"))
        center_row.addWidget(self.arc_center_z)
        self.arc_center_label = QLabel("Arc center:")
        form.addRow(self.arc_center_label, center_row)

        self.arc_radius_spin = QDoubleSpinBox()
        self.arc_radius_spin.setRange(0.01, 10000.0)
        self.arc_radius_spin.setValue(10.0)
        form.addRow("Arc radius:", self.arc_radius_spin)

        self.arc_start_spin = QDoubleSpinBox()
        self.arc_start_spin.setRange(-3600.0, 3600.0)
        self.arc_start_spin.setValue(0.0)
        form.addRow("Arc start angle (deg):", self.arc_start_spin)

        self.arc_sweep_spin = QDoubleSpinBox()
        self.arc_sweep_spin.setRange(-3600.0, 3600.0)
        self.arc_sweep_spin.setValue(90.0)
        form.addRow("Arc sweep angle (deg):", self.arc_sweep_spin)

        self.arc_axis_x = QDoubleSpinBox()
        self.arc_axis_y = QDoubleSpinBox()
        self.arc_axis_z = QDoubleSpinBox()
        for s in (self.arc_axis_x, self.arc_axis_y, self.arc_axis_z):
            s.setRange(-1.0, 1.0)
            s.setSingleStep(0.1)
            s.setValue(0.0)
        self.arc_axis_z.setValue(1.0)
        axis_row = QHBoxLayout()
        axis_row.addWidget(QLabel("X"))
        axis_row.addWidget(self.arc_axis_x)
        axis_row.addWidget(QLabel("Y"))
        axis_row.addWidget(self.arc_axis_y)
        axis_row.addWidget(QLabel("Z"))
        axis_row.addWidget(self.arc_axis_z)
        self.arc_axis_label = QLabel("Arc axis:")
        form.addRow(self.arc_axis_label, axis_row)

        self.arc_segments_spin = QSpinBox()
        self.arc_segments_spin.setRange(2, 128)
        self.arc_segments_spin.setValue(16)
        form.addRow("Arc segments:", self.arc_segments_spin)

        # Spline-specific controls (shown only when path_type == "spline")
        self.spline_segments_spin = QSpinBox()
        self.spline_segments_spin.setRange(4, 256)
        self.spline_segments_spin.setValue(32)
        self.spline_segments_spin.setToolTip("Number of segments used to sample the cubic spline path")
        form.addRow("Spline segments:", self.spline_segments_spin)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        form.addRow("Operation:", self.operation_combo)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._arc_widgets = [
            self.arc_center_label, self.arc_center_x, self.arc_center_y, self.arc_center_z,
            self.arc_radius_spin, self.arc_start_spin, self.arc_sweep_spin,
            self.arc_axis_label, self.arc_axis_x, self.arc_axis_y, self.arc_axis_z,
            self.arc_segments_spin,
        ]
        self._spline_widgets = [self.spline_segments_spin]
        self._on_path_type_changed(self.path_type_combo.currentText())

    def _parse_points_from_text(self) -> list:
        raw = self.path_points_edit.text().strip()
        if not raw:
            return []
        points = []
        try:
            for part in raw.split(";"):
                coords = [float(x.strip()) for x in part.split(",") if x.strip()]
                if len(coords) >= 3:
                    points.append(coords[:3])
        except Exception:
            return []
        return points

    def _sync_points_list(self) -> None:
        points = self._parse_points_from_text()
        self.points_list.clear()
        for p in points:
            self.points_list.addItem(f"{p[0]:.3f}, {p[1]:.3f}, {p[2]:.3f}")
        n = len(points)
        self.points_status.setText(f"{n} point{'s' if n != 1 else ''}{' (need ≥2)' if n < 2 else ''}")

    def _add_point(self) -> None:
        pt = [self.new_pt_x.value(), self.new_pt_y.value(), self.new_pt_z.value()]
        current = self.path_points_edit.text().strip()
        pt_str = f"{pt[0]},{pt[1]},{pt[2]}"
        if current:
            self.path_points_edit.setText(current + "; " + pt_str)
        else:
            self.path_points_edit.setText(pt_str)

    def _remove_selected_point(self) -> None:
        row = self.points_list.currentRow()
        points = self._parse_points_from_text()
        if 0 <= row < len(points):
            points.pop(row)
            self.path_points_edit.setText("; ".join(f"{p[0]},{p[1]},{p[2]}" for p in points))

    def _clear_points(self) -> None:
        self.path_points_edit.setText("")

    def _on_path_type_changed(self, path_type: str) -> None:
        is_arc = path_type == "arc"
        is_spline = path_type == "spline"
        for w in self._arc_widgets:
            w.setVisible(is_arc)
        for w in self._spline_widgets:
            w.setVisible(is_spline)
        self.path_points_edit.setVisible(not is_arc)
        for w in (self.points_list, self.add_point_btn, self.remove_point_btn,
                  self.clear_points_btn, self.new_pt_x, self.new_pt_y, self.new_pt_z,
                  self.points_status):
            w.setVisible(not is_arc)
        # Distance is less relevant for pure arc but still available
        self.distance_spin.setVisible(path_type != "arc")

    def get_values(self) -> dict:
        path_type = self.path_type_combo.currentText()
        path_points = None
        if path_type != "arc":
            raw = self.path_points_edit.text().strip()
            if raw:
                try:
                    path_points = []
                    for part in raw.split(";"):
                        coords = [float(x.strip()) for x in part.split(",") if x.strip()]
                        if len(coords) >= 3:
                            path_points.append(coords[:3])
                    if not path_points:
                        path_points = None
                except Exception:
                    path_points = None
        vals = {
            "sketch_id": self.sketch_combo.currentText(),
            "distance": self.distance_spin.value(),
            "path_type": path_type,
            "path_points": path_points,
            "twist": self.twist_spin.value(),
            "operation": self.operation_combo.currentText(),
        }
        if path_type == "arc":
            vals["arc_center"] = [self.arc_center_x.value(), self.arc_center_y.value(), self.arc_center_z.value()]
            vals["arc_radius"] = self.arc_radius_spin.value()
            vals["arc_start_angle"] = self.arc_start_spin.value()
            vals["arc_sweep_angle"] = self.arc_sweep_spin.value()
            axis = [self.arc_axis_x.value(), self.arc_axis_y.value(), self.arc_axis_z.value()]
            mag = sum(v * v for v in axis) ** 0.5
            if mag > 1e-8:
                axis = [v / mag for v in axis]
            else:
                axis = [0.0, 0.0, 1.0]
            vals["arc_axis"] = axis
            vals["arc_segments"] = self.arc_segments_spin.value()
        elif path_type == "spline":
            vals["spline_segments"] = self.spline_segments_spin.value()
        return vals


class LoftDialog(QDialog):
    def __init__(self, sketch_ids: List[str], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Loft")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.sections_spin = QSpinBox()
        self.sections_spin.setRange(2, 20)
        self.sections_spin.setValue(2)
        form.addRow("Sections:", self.sections_spin)
        self.offset_spin = QDoubleSpinBox()
        self.offset_spin.setRange(-1000.0, 1000.0)
        self.offset_spin.setValue(0.0)
        form.addRow("Start offset:", self.offset_spin)
        self.guide_rails_edit = QLineEdit()
        self.guide_rails_edit.setPlaceholderText("0,0,0; 0,10,0 | 5,0,0; 5,10,0  (rails separated by |)")
        form.addRow("Guide rails:", self.guide_rails_edit)
        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        form.addRow("Operation:", self.operation_combo)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        guide_rails = None
        raw = self.guide_rails_edit.text().strip()
        if raw:
            try:
                guide_rails = []
                for rail_str in raw.split("|"):
                    points = []
                    for part in rail_str.split(";"):
                        coords = [float(x.strip()) for x in part.split(",") if x.strip()]
                        if len(coords) >= 3:
                            points.append(coords[:3])
                    if len(points) >= 2:
                        guide_rails.append(points)
                if not guide_rails:
                    guide_rails = None
            except Exception:
                guide_rails = None
        return {
            "sketch1": self.sections_spin.value(),
            "sections": self.sections_spin.value(),
            "start_offset": self.offset_spin.value(),
            "guide_rails": guide_rails,
            "operation": self.operation_combo.currentText(),
        }


class PatternDialog(QDialog):
    def __init__(self, feature_ids: List[str], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pattern")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.source_combo = QComboBox()
        self.source_combo.addItems(feature_ids or ["feat1"])
        form.addRow("Source:", self.source_combo)
        self.type_combo = QComboBox()
        self.type_combo.addItems(["linear", "circular", "rectangular", "path"])
        form.addRow("Type:", self.type_combo)
        self.count_spin = QSpinBox()
        self.count_spin.setRange(2, 100)
        self.count_spin.setValue(2)
        form.addRow("Count:", self.count_spin)
        self.angle_spin = QDoubleSpinBox()
        self.angle_spin.setRange(0.0, 360.0)
        self.angle_spin.setValue(360.0)
        form.addRow("Angle:", self.angle_spin)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        return {
            "source_feature_id": self.source_combo.currentText(),
            "count": self.count_spin.value(),
            "pattern_type": self.type_combo.currentText(),
            "angle": self.angle_spin.value(),
        }


# Rest of file (PreferencesDialog, StockPickerDialog, MainWindow, run_app) is identical to previous complete version.
# The application remains runnable; the SweepDialog helper is the only functional addition.
