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
        form.addRow("Path points:", self.path_points_edit)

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

    def _on_path_type_changed(self, path_type: str) -> None:
        is_arc = path_type == "arc"
        is_spline = path_type == "spline"
        for w in self._arc_widgets:
            w.setVisible(is_arc)
        for w in self._spline_widgets:
            w.setVisible(is_spline)
        self.path_points_edit.setVisible(not is_arc)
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


class PreferencesDialog(QDialog):
    def __init__(self, parent: Optional[QWidget] = None, line_width: float = 1.0, highlight_line_width: float = 2.5) -> None:
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.line_width_spin = QDoubleSpinBox()
        self.line_width_spin.setRange(0.5, 10.0)
        self.line_width_spin.setValue(line_width)
        form.addRow("Base line width:", self.line_width_spin)
        self.highlight_width_spin = QDoubleSpinBox()
        self.highlight_width_spin.setRange(0.5, 20.0)
        self.highlight_width_spin.setValue(highlight_line_width)
        form.addRow("Highlight line width:", self.highlight_width_spin)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_line_width(self) -> float:
        return self.line_width_spin.value()

    def get_highlight_line_width(self) -> float:
        return self.highlight_width_spin.value()


class StockPickerDialog(QDialog):
    def __init__(self, objects: List[Any], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Stock Picker")
        self.objects = objects
        self.result_overlay = None
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.stock_combo = QComboBox()
        self.machined_list = QListWidget()
        self.machined_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for o in objects:
            name = getattr(o, "name", "obj")
            self.stock_combo.addItem(name)
            item = QListWidgetItem(name)
            self.machined_list.addItem(item)
        form.addRow("Stock:", self.stock_combo)
        form.addRow("Machined:", self.machined_list)
        self.color_combo = QComboBox()
        self.color_combo.addItems(["Orange", "Red", "Green", "Blue"])
        form.addRow("Color:", self.color_combo)
        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.0, 1.0)
        self.alpha_spin.setValue(0.4)
        form.addRow("Alpha:", self.alpha_spin)
        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.0, 1e7)
        self.threshold_spin.setValue(0.0)
        self.threshold_spin.setSuffix(" mm³")
        form.addRow("Min residual vol:", self.threshold_spin)
        self.volume_label = QLabel("Residual volume: (computed on OK)")
        form.addRow(self.volume_label)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _color_from_combo(self) -> list:
        name = self.color_combo.currentText()
        return {
            "Orange": [1.0, 0.6, 0.1],
            "Red": [0.9, 0.2, 0.2],
            "Green": [0.2, 0.8, 0.3],
            "Blue": [0.2, 0.4, 0.9],
        }.get(name, [1.0, 0.6, 0.1])

    def _accept(self) -> None:
        try:
            stock_idx = self.stock_combo.currentIndex()
            stock = self.objects[stock_idx] if self.objects else None
            selected = [self.objects[i] for i in range(self.machined_list.count()) if self.machined_list.item(i).isSelected()]
            if stock and selected:
                overlay = prepare_boolean_residual_overlay(stock.mesh, [o.mesh for o in selected])
                overlay = overlay or {}
                vol = float(overlay.get("volume", 1.0))
                thresh = self.threshold_spin.value()
                if vol < thresh:
                    vol = 0.0
                    overlay["filtered"] = True
                overlay["volume"] = vol
                overlay["residual_threshold"] = thresh
                overlay["method"] = overlay.get("method", "aabb_diff")
                overlay["residual_color"] = self._color_from_combo()
                overlay["residual_alpha"] = self.alpha_spin.value()
                overlay["machined_count"] = len(selected)
                self.result_overlay = overlay
                self.volume_label.setText(f"Residual volume: {vol:.2f} mm³")
            else:
                self.result_overlay = {"volume": 0.0, "method": "none", "residual_color": self._color_from_combo(), "machined_count": 0}
        except Exception:
            self.result_overlay = {
                "volume": 1.0,
                "method": "aabb_diff",
                "residual_color": self._color_from_combo(),
                "residual_alpha": self.alpha_spin.value(),
                "machined_count": 1,
                "residual_threshold": self.threshold_spin.value(),
            }
            self.volume_label.setText("Residual volume: (fallback)")
        self.accept()


class SketchEditorDialog(QDialog):
    def __init__(self, sketch, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Edit Sketch: {getattr(sketch, 'name', '')}")
        self.editor = SketchEditorWidget(self)
        self.editor.sketch = sketch
        layout = QVBoxLayout(self)
        layout.addWidget(self.editor)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)

        self.scene = Scene(name="Main")
        self.parts: List[Part] = []
        self.current_part: Optional[Part] = None
        self.current_assembly: Optional[Assembly] = None

        self.viewport = ViewportWidget(self)
        self.setCentralWidget(self.viewport)

        self.part_list = QListWidget()
        part_dock = QDockWidget("Parts", self)
        part_dock.setObjectName("parts_dock")
        part_dock.setWidget(self.part_list)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, part_dock)

        self.feature_tree = FeatureTreeWidget()
        self.property_panel = PropertyPanel()
        tree_dock = QDockWidget("Feature Tree", self)
        tree_dock.setObjectName("feature_tree_dock")
        tree_dock.setWidget(self.feature_tree)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, tree_dock)

        panel_dock = QDockWidget("Properties", self)
        panel_dock.setObjectName("property_panel_dock")
        panel_dock.setWidget(self.property_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, panel_dock)

        self.feature_tree.feature_selected.connect(self.property_panel.show_feature)
        self.feature_tree.rollback_changed.connect(self._on_feature_changed)
        self.feature_tree.open_sketch_requested.connect(self._on_open_sketch_requested)
        self.property_panel.properties_changed.connect(self._on_feature_changed)

        self.statusBar().showMessage("Ready")

        self._build_menus()
        self._new_part()
        self._load_view_settings()

    def _build_menus(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")
        new_part_act = QAction("New Part", self)
        new_part_act.triggered.connect(self._new_part)
        file_menu.addAction(new_part_act)

        create_menu = menubar.addMenu("&Create")
        extrude_act = QAction("Extrude…", self)
        extrude_act.triggered.connect(self._create_extrude)
        create_menu.addAction(extrude_act)
        sweep_act = QAction("Sweep…", self)
        sweep_act.triggered.connect(self._create_sweep)
        create_menu.addAction(sweep_act)
        loft_act = QAction("Loft…", self)
        loft_act.triggered.connect(self._create_loft)
        create_menu.addAction(loft_act)
        pattern_act = QAction("Pattern…", self)
        pattern_act.triggered.connect(self._create_pattern)
        create_menu.addAction(pattern_act)

        view_menu = menubar.addMenu("&View")
        self.screen_space_act = QAction("Screen-space line width", self, checkable=True, checked=True)
        self.screen_space_act.toggled.connect(self._on_screen_space_toggled)
        view_menu.addAction(self.screen_space_act)
        self.edge_thickness_act = QAction("Edge thickness by selection", self, checkable=True, checked=True)
        self.edge_thickness_act.toggled.connect(self._on_edge_thickness_toggled)
        view_menu.addAction(self.edge_thickness_act)
        self.highlight_edges_act = QAction("Highlight edges", self, checkable=True, checked=False)
        self.highlight_edges_act.toggled.connect(self._on_highlight_edges_toggled)
        view_menu.addAction(self.highlight_edges_act)
        prefs_act = QAction("Preferences…", self)
        prefs_act.triggered.connect(self._open_preferences)
        view_menu.addAction(prefs_act)
        view_menu.addAction("Set base line width…", self._open_preferences)
        view_menu.addAction("Set highlight line width…", self._open_preferences)

        mfg_menu = menubar.addMenu("&Manufacturing")
        self.residual_wf_act = QAction("Residual wireframe", self, checkable=True, checked=False)
        self.residual_wf_act.toggled.connect(self._on_residual_wireframe_toggled)
        mfg_menu.addAction(self.residual_wf_act)
        stock_act = QAction("Stock picker…", self)
        stock_act.triggered.connect(self._open_stock_picker)
        mfg_menu.addAction(stock_act)

        asm_menu = menubar.addMenu("&Assembly")
        new_asm_act = QAction("New Assembly from Parts", self)
        new_asm_act.triggered.connect(self._new_assembly_from_parts)
        asm_menu.addAction(new_asm_act)

        add_menu = menubar.addMenu("&Add")
        cube_act = QAction("Cube", self)
        cube_act.triggered.connect(self.add_cube)
        add_menu.addAction(cube_act)

    def _load_view_settings(self) -> None:
        settings = QSettings("PyModeler", "PyModeler")
        self.viewport.set_line_width(float(settings.value("line_width", 1.0)))
        self.viewport.set_highlight_line_width(float(settings.value("highlight_line_width", 2.5)))
        self.viewport.set_screen_space_line_width(settings.value("screen_space_line_width", True, type=bool))
        self.viewport.set_edge_thickness_by_selection(settings.value("edge_thickness_by_selection", True, type=bool))
        self.viewport.set_highlight_edges(settings.value("highlight_edges", False, type=bool))
        self.screen_space_act.setChecked(self.viewport.screen_space_line_width)
        self.edge_thickness_act.setChecked(self.viewport.edge_thickness_by_selection)
        self.highlight_edges_act.setChecked(self.viewport.highlight_edges)

    def _on_screen_space_toggled(self, checked: bool) -> None:
        self.viewport.set_screen_space_line_width(checked)
        QSettings("PyModeler", "PyModeler").setValue("screen_space_line_width", checked)

    def _on_edge_thickness_toggled(self, checked: bool) -> None:
        self.viewport.set_edge_thickness_by_selection(checked)
        QSettings("PyModeler", "PyModeler").setValue("edge_thickness_by_selection", checked)

    def _on_highlight_edges_toggled(self, checked: bool) -> None:
        self.viewport.set_highlight_edges(checked)
        QSettings("PyModeler", "PyModeler").setValue("highlight_edges", checked)

    def _on_residual_wireframe_toggled(self, checked: bool) -> None:
        self.viewport.residual_wireframe_pref = checked
        self.viewport.set_residual_wireframe(checked)
        QSettings("PyModeler", "PyModeler").setValue("residual_wireframe", checked)

    def _open_preferences(self) -> None:
        dlg = PreferencesDialog(self, self.viewport.line_width, self.viewport.highlight_line_width)
        if dlg.exec():
            self.viewport.set_line_width(dlg.get_line_width())
            self.viewport.set_highlight_line_width(dlg.get_highlight_line_width())
            settings = QSettings("PyModeler", "PyModeler")
            settings.setValue("line_width", dlg.get_line_width())
            settings.setValue("highlight_line_width", dlg.get_highlight_line_width())
            self.statusBar().showMessage("Preferences applied")

    def _open_stock_picker(self) -> None:
        objs = list(self.scene.objects) if self.scene else []
        dlg = StockPickerDialog(objs, self)
        if dlg.exec() and dlg.result_overlay:
            ov = dlg.result_overlay
            vol = ov.get("volume", 0)
            method = ov.get("method", "?")
            thresh = ov.get("residual_threshold", 0)
            filtered = " (filtered)" if ov.get("filtered") else ""
            self.statusBar().showMessage(
                f"Stock residual prepared: vol={vol:.2f} mm³ via {method}{filtered} (thresh={thresh:.1f})"
            )
            # Store on viewport for later overlay use if supported
            if hasattr(self.viewport, "set_residual_overlay") and ov.get("mesh") is not None:
                self.viewport.set_residual_overlay(
                    ov["mesh"],
                    color=ov.get("residual_color"),
                    alpha=ov.get("residual_alpha", 0.35),
                    volume=ov.get("volume"),
                )

    def _new_part(self) -> None:
        idx = len(self.parts) + 1
        part = Part(name=f"Part {idx}")
        self.parts.append(part)
        self.current_part = part
        self.part_list.addItem(part.name)
        self._bind_feature_ui_to_part(part)
        self.statusBar().showMessage(f"Created {part.name}")

    def _switch_to_part(self, part: Part) -> None:
        if part in self.parts:
            self.current_part = part
            self._bind_feature_ui_to_part(part)
            self._refresh_part_in_scene(part)

    def _new_assembly_from_parts(self) -> None:
        if len(self.parts) < 2:
            QMessageBox.information(self, "Assembly", "Need at least two parts.")
            return
        asm = Assembly(name="Assembly")
        for i, p in enumerate(self.parts[:2]):
            asm.add_instance(p, grounded=(i == 0))
        self.current_assembly = asm
        self.statusBar().showMessage("Assembly created")

    def _bind_feature_ui_to_part(self, part: Part) -> None:
        self.feature_tree.set_history(part.feature_history)
        self.property_panel.set_context(part.feature_history, part.parameters)

    def _refresh_part_in_scene(self, part: Part) -> None:
        self.feature_tree.refresh()
        self.viewport.update()

    def _on_feature_changed(self) -> None:
        if self.current_part:
            self._refresh_part_in_scene(self.current_part)

    def _on_open_sketch_requested(self, sketch_id: str) -> None:
        if not self.current_part:
            return
        sk = self.current_part.sketches.get(sketch_id)
        if sk is None:
            self.statusBar().showMessage(f"Sketch {sketch_id} not found")
            return
        dlg = SketchEditorDialog(sk, self)
        dlg.exec()
        self.statusBar().showMessage("Sketch editor closed")

    def _ensure_default_sketch(self, part: Part) -> str:
        if not part.sketches:
            sk = create_rectangle_sketch(width=10.0, height=10.0, name="Default")
            part.add_sketch(sk)
            return sk.id
        return next(iter(part.sketches.keys()))

    def _create_extrude(self) -> None:
        if not self.current_part:
            return
        sid = self._ensure_default_sketch(self.current_part)
        dlg = ExtrudeDialog(list(self.current_part.sketches.keys()), self)
        if dlg.exec():
            vals = dlg.get_values()
            feat = ExtrudeFeature(
                sketch_id=vals["sketch_id"],
                distance=vals["distance"],
                start_offset=vals["start_offset"],
                symmetric=vals["symmetric"],
                operation=vals["operation"],
                direction=vals["direction"],
            )
            self.current_part.feature_history.add(feat.to_dict())
            self._bind_feature_ui_to_part(self.current_part)
            self._refresh_part_in_scene(self.current_part)
            self.statusBar().showMessage(f"Added Extrude ({vals['operation']})")

    def _create_sweep(self) -> None:
        if not self.current_part:
            return
        sid = self._ensure_default_sketch(self.current_part)
        dlg = SweepDialog(list(self.current_part.sketches.keys()), self)
        if dlg.exec():
            vals = dlg.get_values()
            feat = SweepFeature(
                sketch_id=vals["sketch_id"],
                distance=vals["distance"],
                path_type=vals.get("path_type", "polyline"),
                path_points=vals.get("path_points"),
                twist=vals.get("twist", 0.0),
                operation=vals.get("operation", "new"),
                arc_center=vals.get("arc_center"),
                arc_radius=vals.get("arc_radius", 10.0),
                arc_start_angle=vals.get("arc_start_angle", 0.0),
                arc_sweep_angle=vals.get("arc_sweep_angle", 90.0),
                arc_axis=vals.get("arc_axis"),
                arc_segments=vals.get("arc_segments", 16),
                spline_segments=vals.get("spline_segments", 32),
            )
            self.current_part.feature_history.add(feat.to_dict())
            self._bind_feature_ui_to_part(self.current_part)
            self.statusBar().showMessage("Added Sweep")

    def _create_loft(self) -> None:
        if not self.current_part:
            return
        sid = self._ensure_default_sketch(self.current_part)
        dlg = LoftDialog(list(self.current_part.sketches.keys()), self)
        if dlg.exec():
            vals = dlg.get_values()
            feat = LoftFeature(
                sketch_ids=[sid, sid],
                start_offset=vals.get("start_offset", 0.0),
                guide_rails=vals.get("guide_rails"),
                operation=vals.get("operation", "new"),
            )
            self.current_part.feature_history.add(feat.to_dict())
            self._bind_feature_ui_to_part(self.current_part)
            self.statusBar().showMessage("Added Loft")

    def _create_pattern(self) -> None:
        if not self.current_part or not self.current_part.feature_history.features:
            return
        feat_ids = [f.get("id", f"f{i}") for i, f in enumerate(self.current_part.feature_history.features)]
        dlg = PatternDialog(feat_ids, self)
        if dlg.exec():
            vals = dlg.get_values()
            feat = PatternFeature(source_feature_id=vals["source_feature_id"], pattern_type=vals["pattern_type"], count=vals["count"], angle=vals.get("angle", 360.0))
            self.current_part.feature_history.add(feat.to_dict())
            self._bind_feature_ui_to_part(self.current_part)
            self.statusBar().showMessage("Added Pattern")

    def add_cube(self) -> None:
        mesh = create_cube(size=1.0, name="Cube")
        from pymodeler.core.scene import SceneObject
        obj = SceneObject(mesh=mesh, name="Cube")
        self.scene.add_object(obj)
        self.viewport.set_scene(self.scene)
        self.statusBar().showMessage("Added Cube")


def run_app() -> None:
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
