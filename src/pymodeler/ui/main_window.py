"""Main application window for PyModeler.

Functional shell that wires FeatureTree, PropertyPanel, Viewport,
creation dialogs (including expanded Extrude + Sweep control-point helper),
View/Manufacturing menus, and headless-safe test hooks.
All major data remains schema-validated.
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

        # Closed path option (polyline / spline)
        self.closed_check = QCheckBox("Closed path")
        self.closed_check.setToolTip("Close the path by connecting the last point back to the first (polyline / spline only)")
        form.addRow(self.closed_check)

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
        self._closed_widgets = [self.closed_check]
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
        for w in self._closed_widgets:
            w.setVisible(not is_arc)
        self.path_points_edit.setVisible(not is_arc)
        for w in (self.points_list, self.add_point_btn, self.remove_point_btn,
                  self.clear_points_btn, self.new_pt_x, self.new_pt_y, self.new_pt_z,
                  self.points_status):
            w.setVisible(not is_arc)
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
            "closed": self.closed_check.isChecked() and path_type != "arc",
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
        self.guide_closed_cb = QCheckBox("Closed guide rails")
        self.guide_closed_cb.setToolTip("Treat guide rails as closed loops when sampling intermediate stations")
        form.addRow("", self.guide_closed_cb)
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
            "sections": self.sections_spin.value(),
            "start_offset": int(self.offset_spin.value()),
            "guide_rails": guide_rails,
            "guide_closed": self.guide_closed_cb.isChecked(),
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


# ---------------------------------------------------------------------------
# Stock picker + Preferences
# ---------------------------------------------------------------------------

class StockPickerDialog(QDialog):
    def __init__(self, objects: list, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Stock Picker")
        self.objects = objects
        self.result_overlay = None
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.stock_combo = QComboBox()
        for o in objects:
            self.stock_combo.addItem(getattr(o, "name", "obj"))
        form.addRow("Stock mesh:", self.stock_combo)

        self.machined_list = QListWidget()
        self.machined_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for o in objects:
            item = QListWidgetItem(getattr(o, "name", "obj"))
            self.machined_list.addItem(item)
        form.addRow("Machined bodies:", self.machined_list)

        self.color_combo = QComboBox()
        self.color_combo.addItems(["Orange", "Red", "Blue", "Green"])
        form.addRow("Residual color:", self.color_combo)

        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.05, 1.0)
        self.alpha_spin.setValue(0.4)
        self.alpha_spin.setSingleStep(0.05)
        form.addRow("Alpha:", self.alpha_spin)

        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.0, 1e9)
        self.threshold_spin.setValue(0.0)
        self.threshold_spin.setSuffix(" mm³")
        form.addRow("Min volume filter:", self.threshold_spin)

        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self) -> None:
        stock_idx = self.stock_combo.currentIndex()
        if stock_idx < 0 or stock_idx >= len(self.objects):
            self.reject()
            return
        stock = self.objects[stock_idx].mesh
        machined = []
        for i in range(self.machined_list.count()):
            if self.machined_list.item(i).isSelected():
                if i < len(self.objects):
                    machined.append(self.objects[i].mesh)
        if not machined:
            # default to all non-stock
            for i, o in enumerate(self.objects):
                if i != stock_idx:
                    machined.append(o.mesh)
        color_name = self.color_combo.currentText()
        color_map = {
            "Orange": [1.0, 0.6, 0.1],
            "Red": [0.9, 0.2, 0.2],
            "Blue": [0.2, 0.4, 0.9],
            "Green": [0.2, 0.8, 0.3],
        }
        color = color_map.get(color_name, [1.0, 0.6, 0.1])
        alpha = self.alpha_spin.value()
        threshold = self.threshold_spin.value()

        overlay = prepare_boolean_residual_overlay(
            stock, machined, residual_color=color, residual_alpha=alpha
        ) or {}
        volume = overlay.get("volume", 0.0)
        filtered = volume < threshold
        overlay["volume"] = 0.0 if filtered else volume
        overlay["filtered"] = filtered
        overlay["residual_threshold"] = threshold
        overlay["residual_color"] = color
        overlay["residual_alpha"] = alpha
        overlay["machined_count"] = len(machined)
        self.result_overlay = overlay
        self.accept()


class PreferencesDialog(QDialog):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.base_width = QDoubleSpinBox()
        self.base_width.setRange(0.5, 20.0)
        self.base_width.setValue(1.0)
        form.addRow("Base line width:", self.base_width)
        self.hi_width = QDoubleSpinBox()
        self.hi_width.setRange(0.5, 20.0)
        self.hi_width.setValue(2.0)
        form.addRow("Highlight line width:", self.hi_width)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class SketchEditorDialog(QDialog):
    def __init__(self, sketch, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Sketch")
        layout = QVBoxLayout(self)
        self.editor = SketchEditorWidget()
        self.editor.set_sketch(sketch)
        layout.addWidget(self.editor)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)

        self.scene = Scene()
        self.parts: List[Part] = []
        self.current_part = Part(name="Part 1")
        self.parts.append(self.current_part)

        # Viewport
        self.viewport = ViewportWidget()
        self.setCentralWidget(self.viewport)

        # Feature tree dock
        self.feature_tree = FeatureTreeWidget()
        self.feature_tree_dock = QDockWidget("Feature Tree", self)
        self.feature_tree_dock.setObjectName("feature_tree_dock")
        self.feature_tree_dock.setWidget(self.feature_tree)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.feature_tree_dock)

        # Property panel dock
        self.property_panel = PropertyPanel()
        self.property_panel_dock = QDockWidget("Properties", self)
        self.property_panel_dock.setObjectName("property_panel_dock")
        self.property_panel_dock.setWidget(self.property_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.property_panel_dock)

        self.feature_tree.feature_selected.connect(self.property_panel.show_feature)
        self.feature_tree.rollback_changed.connect(self._on_feature_changed)
        self.feature_tree.open_sketch_requested.connect(self._on_open_sketch_requested)
        self.property_panel.properties_changed.connect(self._on_feature_changed)

        self._bind_feature_ui_to_part(self.current_part)

        # Menus
        self._build_menus()

        # Status
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")

        self._load_view_settings()

    def _build_menus(self) -> None:
        mb = self.menuBar()

        # File
        file_menu = mb.addMenu("&File")
        quit_act = QAction("Quit", self)
        quit_act.triggered.connect(self.close)
        file_menu.addAction(quit_act)

        # Create
        create_menu = mb.addMenu("&Create")
        create_menu.addAction("Cube", self._add_cube)
        create_menu.addAction("Extrude…", self._create_extrude)
        create_menu.addAction("Sweep…", self._create_sweep)
        create_menu.addAction("Loft…", self._create_loft)
        create_menu.addAction("Pattern…", self._create_pattern)

        # View
        view_menu = mb.addMenu("&View")
        self.act_screen_space = QAction("Screen-space line width", self, checkable=True, checked=True)
        self.act_screen_space.toggled.connect(self._toggle_screen_space)
        view_menu.addAction(self.act_screen_space)

        self.act_edge_thick = QAction("Edge thickness by selection", self, checkable=True, checked=True)
        self.act_edge_thick.toggled.connect(self._toggle_edge_thickness)
        view_menu.addAction(self.act_edge_thick)

        self.act_highlight = QAction("Highlight edges", self, checkable=True, checked=False)
        self.act_highlight.toggled.connect(self._toggle_highlight_edges)
        view_menu.addAction(self.act_highlight)

        view_menu.addAction("Set base line width…", self._set_base_line_width)
        view_menu.addAction("Set highlight line width…", self._set_highlight_line_width)

        # Manufacturing
        mfg_menu = mb.addMenu("&Manufacturing")
        mfg_menu.addAction("Stock Picker…", self._open_stock_picker)

    def _bind_feature_ui_to_part(self, part: Part) -> None:
        self.current_part = part
        self.feature_tree.set_history(part.feature_history)
        self.property_panel.set_context(part.feature_history, part.parameters)

    def _refresh_part_in_scene(self, part: Part) -> None:
        # Headless-safe stub; real rebuild would update scene objects
        self.status.showMessage(f"Refreshed {part.name}")

    def _on_feature_changed(self) -> None:
        self._refresh_part_in_scene(self.current_part)
        self.feature_tree.refresh()

    def _on_open_sketch_requested(self, sketch_id: str) -> None:
        sk = None
        for s in getattr(self.current_part, "sketches", []):
            if getattr(s, "id", None) == sketch_id:
                sk = s
                break
        if sk is None:
            self.status.showMessage(f"Sketch {sketch_id} not found")
            return
        dlg = SketchEditorDialog(sk, self)
        dlg.exec()
        self.status.showMessage("Sketch editor closed")

    def _add_cube(self) -> None:
        cube = create_cube(size=10.0, name="Cube")
        # Simple scene add stub
        self.status.showMessage("Added cube")

    def _create_extrude(self) -> None:
        sketch_ids = [getattr(s, "id", "sk") for s in getattr(self.current_part, "sketches", [])]
        dlg = ExtrudeDialog(sketch_ids or ["default"], self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            feat = ExtrudeFeature(**{k: v for k, v in vals.items() if k in ("sketch_id", "distance", "start_offset", "symmetric", "operation", "direction")})
            self.current_part.add_feature(feat)
            self._bind_feature_ui_to_part(self.current_part)
            self._refresh_part_in_scene(self.current_part)

    def _create_sweep(self) -> None:
        sketch_ids = [getattr(s, "id", "sk") for s in getattr(self.current_part, "sketches", [])]
        dlg = SweepDialog(sketch_ids or ["default"], self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            allowed = {"sketch_id", "distance", "path_type", "path_points", "twist", "operation",
                       "arc_center", "arc_radius", "arc_start_angle", "arc_sweep_angle", "arc_axis", "arc_segments", "spline_segments", "closed"}
            feat = SweepFeature(**{k: v for k, v in vals.items() if k in allowed})
            self.current_part.add_feature(feat)
            self._bind_feature_ui_to_part(self.current_part)
            self._refresh_part_in_scene(self.current_part)

    def _create_loft(self) -> None:
        sketch_ids = list(getattr(self.current_part, "sketches", {}).keys()) or ["sk1", "sk2"]
        dlg = LoftDialog(sketch_ids, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            # Ensure at least two sketch ids
            if len(sketch_ids) < 2:
                sketch_ids = sketch_ids + ["sk2"][:2 - len(sketch_ids)]
            allowed = {"sections", "start_offset", "guide_rails", "guide_closed", "operation", "resample_count"}
            kwargs = {k: v for k, v in vals.items() if k in allowed and v is not None}
            kwargs["sketch_ids"] = sketch_ids[: max(2, len(sketch_ids))]
            feat = LoftFeature(**kwargs)
            self.current_part.add_feature(feat)
            self._bind_feature_ui_to_part(self.current_part)
            self._refresh_part_in_scene(self.current_part)
            self.status.showMessage(f"Loft created: {feat.id}")

    def _create_pattern(self) -> None:
        feat_ids = [f.get("id", "f") for f in getattr(self.current_part.feature_history, "features", [])]
        dlg = PatternDialog(feat_ids or ["feat1"], self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.status.showMessage("Pattern created (stub)")

    def _open_stock_picker(self) -> None:
        objs = []
        class Simple:
            def __init__(self, mesh, name):
                self.mesh = mesh
                self.name = name
        if not objs:
            from pymodeler.core import create_stock_box
            objs = [
                Simple(create_stock_box(20, 20, 10, name="Stock"), "Stock"),
                Simple(create_cube(size=6.0, name="Body"), "Body"),
            ]
        dlg = StockPickerDialog(objs, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_overlay:
            self.status.showMessage(f"Residual overlay volume={dlg.result_overlay.get('volume', 0):.1f}")

    def _toggle_screen_space(self, checked: bool) -> None:
        self.viewport.screen_space_line_width = checked
        QSettings("PyModeler", "PyModeler").setValue("view/screen_space_line_width", checked)

    def _toggle_edge_thickness(self, checked: bool) -> None:
        self.viewport.edge_thickness_by_selection = checked
        QSettings("PyModeler", "PyModeler").setValue("view/edge_thickness_by_selection", checked)

    def _toggle_highlight_edges(self, checked: bool) -> None:
        self.viewport.highlight_edges = checked
        QSettings("PyModeler", "PyModeler").setValue("view/highlight_edges", checked)

    def _set_base_line_width(self) -> None:
        dlg = PreferencesDialog(self)
        dlg.base_width.setValue(getattr(self.viewport, "line_width", 1.0))
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.viewport.set_line_width(dlg.base_width.value())
            QSettings("PyModeler", "PyModeler").setValue("view/line_width", dlg.base_width.value())

    def _set_highlight_line_width(self) -> None:
        dlg = PreferencesDialog(self)
        dlg.hi_width.setValue(getattr(self.viewport, "highlight_line_width", 2.0))
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.viewport.set_highlight_line_width(dlg.hi_width.value())
            QSettings("PyModeler", "PyModeler").setValue("view/highlight_line_width", dlg.hi_width.value())

    def _load_view_settings(self) -> None:
        s = QSettings("PyModeler", "PyModeler")
        ss = s.value("view/screen_space_line_width", True, type=bool)
        et = s.value("view/edge_thickness_by_selection", True, type=bool)
        he = s.value("view/highlight_edges", False, type=bool)
        lw = float(s.value("view/line_width", 1.0))
        hlw = float(s.value("view/highlight_line_width", 2.0))
        self.act_screen_space.setChecked(ss)
        self.act_edge_thick.setChecked(et)
        self.act_highlight.setChecked(he)
        self.viewport.screen_space_line_width = ss
        self.viewport.edge_thickness_by_selection = et
        self.viewport.highlight_edges = he
        if hasattr(self.viewport, "set_line_width"):
            self.viewport.set_line_width(lw)
        if hasattr(self.viewport, "set_highlight_line_width"):
            self.viewport.set_highlight_line_width(hlw)


def run_app() -> None:
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    app.exec()


if __name__ == "__main__":
    run_app()
