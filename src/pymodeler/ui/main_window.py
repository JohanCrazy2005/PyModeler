"""Main application window for PyModeler.

Provides the primary UI shell: menus (File, Edit, Create, View, Manufacturing),
viewport, scene, parts, feature tree + property panel for live editing/rollback,
history, and dialogs for extrude and stock picking.
All view-menu line-path preferences persist via QSettings.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDockWidget,
    QDoubleSpinBox,
    QInputDialog,
    QLabel,
    QListWidget,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core import (
    Scene,
    create_cube,
    CommandStack,
    ExtrudeMeshCommand,
    list_stock_mesh_candidates,
    prepare_boolean_residual_overlay,
    prepare_multi_body_residual_overlay,
    Part,
    Sketch,
    create_rectangle_sketch,
    SweepFeature,
    LoftFeature,
    PatternFeature,
)
from pymodeler.render.viewport import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.ui.sketch_editor import SketchEditorWidget


class ExtrudeDialog(QDialog):
    """Simple extrude parameters dialog."""

    def __init__(self, parent=None, default_distance: float = 1.0):
        super().__init__(parent)
        self.setWindowTitle("Extrude")
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Distance:"))
        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 10000.0)
        self.distance_spin.setValue(default_distance)
        layout.addWidget(self.distance_spin)

        layout.addWidget(QLabel("Direction:"))
        self.axis_combo = QComboBox()
        self.axis_combo.addItems(["Average Normal", "X Axis", "Y Axis", "Z Axis"])
        layout.addWidget(self.axis_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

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

    def __init__(self, sketch_ids: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sweep")
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Profile Sketch:"))
        self.sketch_combo = QComboBox()
        self.sketch_combo.addItems(sketch_ids or ["default"])
        layout.addWidget(self.sketch_combo)

        layout.addWidget(QLabel("Distance:"))
        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 10000.0)
        self.distance_spin.setValue(10.0)
        layout.addWidget(self.distance_spin)

        layout.addWidget(QLabel("Path Type:"))
        self.path_combo = QComboBox()
        self.path_combo.addItems(["polyline", "arc", "spline"])
        layout.addWidget(self.path_combo)

        layout.addWidget(QLabel("Twist (degrees):"))
        self.twist_spin = QDoubleSpinBox()
        self.twist_spin.setRange(-720.0, 720.0)
        self.twist_spin.setValue(0.0)
        self.twist_spin.setSingleStep(15.0)
        layout.addWidget(self.twist_spin)

        layout.addWidget(QLabel("Operation:"))
        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        layout.addWidget(self.operation_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        return {
            "sketch_id": self.sketch_combo.currentText(),
            "distance": float(self.distance_spin.value()),
            "path_type": self.path_combo.currentText(),
            "twist": float(self.twist_spin.value()),
            "operation": self.operation_combo.currentText(),
        }


class LoftDialog(QDialog):
    """Dialog for creating a Loft feature."""

    def __init__(self, sketch_ids: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Loft")
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Section 1 Sketch:"))
        self.sketch1_combo = QComboBox()
        self.sketch1_combo.addItems(sketch_ids or ["default"])
        layout.addWidget(self.sketch1_combo)

        layout.addWidget(QLabel("Section 2 Sketch:"))
        self.sketch2_combo = QComboBox()
        self.sketch2_combo.addItems(sketch_ids or ["default"])
        layout.addWidget(self.sketch2_combo)

        layout.addWidget(QLabel("Sections:"))
        self.sections_spin = QDoubleSpinBox()
        self.sections_spin.setRange(1, 20)
        self.sections_spin.setValue(2)
        self.sections_spin.setDecimals(0)
        layout.addWidget(self.sections_spin)

        layout.addWidget(QLabel("Start Offset (index):"))
        self.offset_spin = QDoubleSpinBox()
        self.offset_spin.setRange(0, 10)
        self.offset_spin.setValue(0)
        self.offset_spin.setDecimals(0)
        layout.addWidget(self.offset_spin)

        layout.addWidget(QLabel("Operation:"))
        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["new", "join", "cut", "intersect"])
        layout.addWidget(self.operation_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        return {
            "sketch1": self.sketch1_combo.currentText(),
            "sketch2": self.sketch2_combo.currentText(),
            "sections": int(self.sections_spin.value()),
            "start_offset": int(self.offset_spin.value()),
            "operation": self.operation_combo.currentText(),
        }


class PatternDialog(QDialog):
    """Dialog for creating a Pattern feature."""

    def __init__(self, feature_ids: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pattern")
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Source Feature:"))
        self.source_combo = QComboBox()
        self.source_combo.addItems(feature_ids or ["none"])
        layout.addWidget(self.source_combo)

        layout.addWidget(QLabel("Pattern Type:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["linear", "circular", "rectangular", "path"])
        layout.addWidget(self.type_combo)

        layout.addWidget(QLabel("Count:"))
        self.count_spin = QDoubleSpinBox()
        self.count_spin.setRange(2, 100)
        self.count_spin.setValue(3)
        self.count_spin.setDecimals(0)
        layout.addWidget(self.count_spin)

        layout.addWidget(QLabel("Spacing:"))
        self.spacing_spin = QDoubleSpinBox()
        self.spacing_spin.setRange(0.1, 10000.0)
        self.spacing_spin.setValue(10.0)
        layout.addWidget(self.spacing_spin)

        layout.addWidget(QLabel("Angle (circular, degrees):"))
        self.angle_spin = QDoubleSpinBox()
        self.angle_spin.setRange(1.0, 360.0)
        self.angle_spin.setValue(360.0)
        layout.addWidget(self.angle_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        return {
            "source_feature_id": self.source_combo.currentText(),
            "pattern_type": self.type_combo.currentText(),
            "count": int(self.count_spin.value()),
            "spacing": float(self.spacing_spin.value()),
            "angle": float(self.angle_spin.value()),
        }


class StockPickerDialog(QDialog):
    """Dialog to pick stock mesh and machined bodies, then prepare residual overlay."""

    def __init__(self, objects: List[Any], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Stock Picker")
        self.objects = objects
        self.result_overlay: Optional[dict] = None

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Stock mesh:"))
        self.stock_combo = QComboBox()
        cands = list_stock_mesh_candidates(objects)
        for c in cands:
            self.stock_combo.addItem(c["name"], c["mesh"])
        layout.addWidget(self.stock_combo)

        layout.addWidget(QLabel("Machined bodies (multi-select):"))
        self.machined_list = QListWidget()
        self.machined_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for obj in objects:
            name = getattr(obj, "name", "obj")
            self.machined_list.addItem(name)
        layout.addWidget(self.machined_list)

        layout.addWidget(QLabel("Residual color:"))
        self.color_combo = QComboBox()
        self.color_combo.addItems(["Orange", "Red", "Yellow", "Green"])
        layout.addWidget(self.color_combo)

        layout.addWidget(QLabel("Alpha:"))
        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.05, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setValue(0.35)
        layout.addWidget(self.alpha_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _color_from_combo(self) -> List[float]:
        name = self.color_combo.currentText().lower()
        return {
            "orange": [1.0, 0.6, 0.1],
            "red": [0.9, 0.2, 0.2],
            "yellow": [1.0, 0.9, 0.2],
            "green": [0.2, 0.8, 0.3],
        }.get(name, [1.0, 0.6, 0.1])

    def _accept(self) -> None:
        stock_mesh = self.stock_combo.currentData()
        if stock_mesh is None:
            self.reject()
            return

        selected_items = self.machined_list.selectedItems()
        machined_meshes = []
        for item in selected_items:
            name = item.text()
            for obj in self.objects:
                if getattr(obj, "name", "") == name:
                    m = getattr(obj, "mesh", None)
                    if m is not None and m is not stock_mesh:
                        machined_meshes.append(m)
                    break

        color = self._color_from_combo()
        alpha = float(self.alpha_spin.value())

        if len(machined_meshes) > 1:
            self.result_overlay = prepare_multi_body_residual_overlay(
                stock_mesh, machined_meshes, color=color, alpha=alpha
            )
        elif machined_meshes:
            self.result_overlay = prepare_boolean_residual_overlay(
                stock_mesh, machined_meshes[0], color=color, alpha=alpha
            )
        else:
            self.result_overlay = prepare_boolean_residual_overlay(
                stock_mesh, stock_mesh, color=color, alpha=alpha
            )
        self.accept()


class SketchEditorDialog(QDialog):
    """Modal dialog hosting SketchEditorWidget for a given Sketch."""

    def __init__(self, sketch, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Edit Sketch: {getattr(sketch, 'name', sketch.id)}")
        self.resize(900, 700)
        layout = QVBoxLayout(self)
        self.editor = SketchEditorWidget(self)
        self.editor.set_sketch(sketch)
        layout.addWidget(self.editor)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.accept)  # Close acts as accept
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    def get_editor(self) -> SketchEditorWidget:
        return self.editor


class PreferencesDialog(QDialog):
    """Preferences dialog with line-width spinboxes (replaces ad-hoc QInputDialogs)."""

    def __init__(self, parent=None, line_width: float = 1.0, highlight_line_width: float = 2.5):
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Base line width:"))
        self.line_width_spin = QDoubleSpinBox()
        self.line_width_spin.setRange(0.5, 20.0)
        self.line_width_spin.setSingleStep(0.5)
        self.line_width_spin.setValue(line_width)
        layout.addWidget(self.line_width_spin)

        layout.addWidget(QLabel("Highlight line width:"))
        self.highlight_width_spin = QDoubleSpinBox()
        self.highlight_width_spin.setRange(0.5, 30.0)
        self.highlight_width_spin.setSingleStep(0.5)
        self.highlight_width_spin.setValue(highlight_line_width)
        layout.addWidget(self.highlight_width_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_line_width(self) -> float:
        return float(self.line_width_spin.value())

    def get_highlight_line_width(self) -> float:
        return float(self.highlight_width_spin.value())


class MainWindow(QMainWindow):
    """Primary application window."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)

        self.scene = Scene(name="Main Scene")
        self.parts: List[Any] = []  # simple list of part-like objects
        self.history = CommandStack()
        self.current_part = Part(name="Part 1")
        self.parts.append(self.current_part)

        self.viewport = ViewportWidget(self)
        self.viewport.set_scene(self.scene)
        self.setCentralWidget(self.viewport)

        # Feature tree + property panel for live editing and rollback
        self.feature_tree = FeatureTreeWidget(self)
        self.property_panel = PropertyPanel(self)
        self._wire_feature_ui()

        self._build_menus()
        self._load_view_preferences()

    def _wire_feature_ui(self) -> None:
        """Dock the feature tree and property panel; connect live edit / rollback signals."""
        # Left dock: feature tree
        tree_dock = QDockWidget("Feature Tree", self)
        tree_dock.setWidget(self.feature_tree)
        tree_dock.setObjectName("feature_tree_dock")
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, tree_dock)

        # Right dock: property panel
        prop_dock = QDockWidget("Properties", self)
        prop_dock.setWidget(self.property_panel)
        prop_dock.setObjectName("property_panel_dock")
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, prop_dock)

        # Wire signals
        self.feature_tree.feature_selected.connect(self.property_panel.show_feature)
        self.feature_tree.rollback_changed.connect(self._on_feature_tree_changed)
        self.property_panel.properties_changed.connect(self._on_feature_tree_changed)
        self.feature_tree.open_sketch_requested.connect(self._on_open_sketch_requested)

        # Initial context from current part
        self._bind_feature_ui_to_part(self.current_part)

    def _bind_feature_ui_to_part(self, part: Part) -> None:
        """Point tree and panel at the given part's history and parameters."""
        self.feature_tree.set_history(part.feature_history)
        self.property_panel.set_context(part.feature_history, part.parameters)

    def _on_feature_tree_changed(self) -> None:
        """Rollback, suppress, rename, or property edit → recompute and refresh scene."""
        self._refresh_part_in_scene(self.current_part)
        # Tree may need visual update (suppression styling)
        if self.feature_tree.history is not None:
            self.feature_tree.refresh()
        self.statusBar().showMessage("Feature history updated", 1500)

    def _on_open_sketch_requested(self, sketch_id: str) -> None:
        """Open the SketchEditor dialog for the requested sketch id."""
        if not sketch_id:
            self.statusBar().showMessage("No sketch id provided", 2000)
            return
        sketch = self.current_part.sketches.get(sketch_id)
        if sketch is None:
            self.statusBar().showMessage(f"Sketch not found: {sketch_id}", 2000)
            return
        dlg = SketchEditorDialog(sketch, self)
        # Live refresh while editing
        dlg.editor.sketch_changed.connect(lambda: self._refresh_part_in_scene(self.current_part))
        dlg.exec()
        # Final refresh after close
        self._refresh_part_in_scene(self.current_part)
        self.statusBar().showMessage(f"Closed sketch editor: {sketch.name}", 1500)

    # ------------------------------------------------------------------ menus
    def _build_menus(self) -> None:
        menubar = self.menuBar()

        # File
        file_menu = menubar.addMenu("&File")
        file_menu.addAction("New", self._new_scene)
        file_menu.addAction("Exit", self.close)

        # Edit
        edit_menu = menubar.addMenu("&Edit")
        edit_menu.addAction("Undo", self.undo)
        edit_menu.addAction("Add Cube", self.add_cube)

        # Create
        create_menu = menubar.addMenu("&Create")
        create_menu.addAction("Extrude…", self._open_extrude)
        create_menu.addAction("Sweep…", self._open_sweep)
        create_menu.addAction("Loft…", self._open_loft)
        create_menu.addAction("Pattern…", self._open_pattern)

        # View
        view_menu = menubar.addMenu("&View")
        self._screen_space_act = view_menu.addAction("Screen-space line width")
        self._screen_space_act.setCheckable(True)
        self._screen_space_act.setChecked(True)
        self._screen_space_act.toggled.connect(self._on_screen_space_toggled)

        self._edge_thick_act = view_menu.addAction("Edge thickness by selection")
        self._edge_thick_act.setCheckable(True)
        self._edge_thick_act.setChecked(True)
        self._edge_thick_act.toggled.connect(self._on_edge_thickness_toggled)

        self._highlight_edges_act = view_menu.addAction("Highlight edges")
        self._highlight_edges_act.setCheckable(True)
        self._highlight_edges_act.setChecked(False)
        self._highlight_edges_act.toggled.connect(self._on_highlight_edges_toggled)

        view_menu.addSeparator()
        view_menu.addAction("Set base line width…", self._set_base_line_width)
        view_menu.addAction("Set highlight line width…", self._set_highlight_line_width)
        view_menu.addSeparator()
        view_menu.addAction("Preferences…", self._open_preferences)

        # Manufacturing
        mfg_menu = menubar.addMenu("&Manufacturing")
        mfg_menu.addAction("Stock Picker…", self._open_stock_picker)
        mfg_menu.addAction("Show Non-Rect Residual Overlay…", lambda: None)
        mfg_menu.addSeparator()
        self._residual_wireframe_act = mfg_menu.addAction("Residual wireframe")
        self._residual_wireframe_act.setCheckable(True)
        self._residual_wireframe_act.setChecked(False)
        self._residual_wireframe_act.toggled.connect(self._on_residual_wireframe_toggled)

    def _load_view_preferences(self) -> None:
        s = QSettings("PyModeler", "PyModeler")
        screen = s.value("view/screen_space_line_width", True, type=bool)
        edge = s.value("view/edge_thickness_by_selection", True, type=bool)
        hi = s.value("view/highlight_edges", False, type=bool)
        lw = float(s.value("view/line_width", 1.0) or 1.0)
        hlw = float(s.value("view/highlight_line_width", 2.5) or 2.5)
        residual_wf = s.value("mfg/residual_wireframe", False, type=bool)

        # Block signals while restoring checkboxes
        self._screen_space_act.blockSignals(True)
        self._edge_thick_act.blockSignals(True)
        self._highlight_edges_act.blockSignals(True)
        self._residual_wireframe_act.blockSignals(True)

        self._screen_space_act.setChecked(screen)
        self._edge_thick_act.setChecked(edge)
        self._highlight_edges_act.setChecked(hi)
        self._residual_wireframe_act.setChecked(residual_wf)

        self._screen_space_act.blockSignals(False)
        self._edge_thick_act.blockSignals(False)
        self._highlight_edges_act.blockSignals(False)
        self._residual_wireframe_act.blockSignals(False)

        self.viewport.set_screen_space_line_width(screen)
        self.viewport.set_edge_thickness_by_selection(edge)
        self.viewport.set_highlight_edges(hi)
        self.viewport.set_line_width(lw)
        self.viewport.set_highlight_line_width(hlw)
        self.viewport.set_residual_wireframe(residual_wf)

    def _save_view_pref(self, key: str, value: Any) -> None:
        s = QSettings("PyModeler", "PyModeler")
        s.setValue(key, value)
        s.sync()

    def _on_screen_space_toggled(self, checked: bool) -> None:
        self.viewport.set_screen_space_line_width(checked)
        self._save_view_pref("view/screen_space_line_width", checked)
        self.statusBar().showMessage(f"Screen-space line width: {checked}", 2000)

    def _on_edge_thickness_toggled(self, checked: bool) -> None:
        self.viewport.set_edge_thickness_by_selection(checked)
        self._save_view_pref("view/edge_thickness_by_selection", checked)
        self.statusBar().showMessage(f"Edge thickness by selection: {checked}", 2000)

    def _on_highlight_edges_toggled(self, checked: bool) -> None:
        self.viewport.set_highlight_edges(checked)
        self._save_view_pref("view/highlight_edges", checked)
        self.statusBar().showMessage(f"Highlight edges: {checked}", 2000)

    def _on_residual_wireframe_toggled(self, checked: bool) -> None:
        self.viewport.set_residual_wireframe(checked)
        self._save_view_pref("mfg/residual_wireframe", checked)
        self.statusBar().showMessage(f"Residual wireframe: {checked}", 2000)

    def _set_base_line_width(self) -> None:
        val, ok = QInputDialog.getDouble(
            self, "Base line width", "Width:", self.viewport.line_width, 0.5, 20.0, 1
        )
        if ok:
            self.viewport.set_line_width(val)
            self._save_view_pref("view/line_width", val)
            self.statusBar().showMessage(f"Base line width set to {val}", 2000)

    def _set_highlight_line_width(self) -> None:
        val, ok = QInputDialog.getDouble(
            self,
            "Highlight line width",
            "Width:",
            self.viewport.highlight_line_width,
            0.5,
            30.0,
            1,
        )
        if ok:
            self.viewport.set_highlight_line_width(val)
            self._save_view_pref("view/highlight_line_width", val)
            self.statusBar().showMessage(f"Highlight line width set to {val}", 2000)

    def _open_preferences(self) -> None:
        dlg = PreferencesDialog(
            self,
            line_width=self.viewport.line_width,
            highlight_line_width=self.viewport.highlight_line_width,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            lw = dlg.get_line_width()
            hlw = dlg.get_highlight_line_width()
            self.viewport.set_line_width(lw)
            self.viewport.set_highlight_line_width(hlw)
            self._save_view_pref("view/line_width", lw)
            self._save_view_pref("view/highlight_line_width", hlw)
            self.statusBar().showMessage(
                f"Line widths updated: base={lw}, highlight={hlw}", 2000
            )

    def _new_scene(self) -> None:
        self.scene = Scene(name="Main Scene")
        self.viewport.set_scene(self.scene)
        self.current_part = Part(name="Part 1")
        self.parts = [self.current_part]
        self._bind_feature_ui_to_part(self.current_part)
        self.statusBar().showMessage("New scene", 2000)

    def undo(self) -> None:
        cmd = self.history.undo()
        if cmd is not None:
            self.viewport.update()
            self.statusBar().showMessage("Undo", 2000)

    def add_cube(self) -> None:
        cube = create_cube(size=1.0, name="Cube")
        from pymodeler.core import SceneObject
        obj = SceneObject(name="Cube", mesh=cube)
        self.scene.add_object(obj)
        self.viewport.set_scene(self.scene)
        self.viewport.update()
        self.statusBar().showMessage("Cube added", 2000)

    def _open_stock_picker(self) -> None:
        dlg = StockPickerDialog(self.scene.objects, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_overlay:
            ov = dlg.result_overlay
            self.viewport.set_residual_overlay(ov)
            self.statusBar().showMessage(
                f"Residual overlay ready (vol={ov.get('volume', 0):.2f})", 3000
            )

    def _ensure_default_sketch(self, part: Part) -> str:
        """Ensure the part has at least one sketch; create a rectangle if none exist."""
        if part.sketches:
            return next(iter(part.sketches))
        sk = create_rectangle_sketch(width=10.0, height=5.0, name="Default Sketch")
        part.add_sketch(sk)
        return sk.id

    def _refresh_part_in_scene(self, part: Part) -> None:
        """Recompute part body and update / add it to the scene."""
        body = part.recompute()
        if body is None:
            return
        # Remove previous body object if present
        for obj in list(self.scene.objects):
            if getattr(obj, "name", "") == part.name:
                self.scene.remove_object(obj)
                break
        from pymodeler.core import SceneObject
        obj = SceneObject(name=part.name, mesh=body)
        self.scene.add_object(obj)
        self.viewport.set_scene(self.scene)
        self.viewport.update()

    def _open_extrude(self) -> None:
        dlg = ExtrudeDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        part = self.current_part
        sid = self._ensure_default_sketch(part)
        dist = dlg.get_distance()
        direction = dlg.get_direction()
        from pymodeler.core import ExtrudeFeature
        feat = ExtrudeFeature(sketch_id=sid, distance=dist, direction=direction)
        part.feature_history.add(feat.to_dict())
        self._refresh_part_in_scene(part)
        self._bind_feature_ui_to_part(part)
        self.statusBar().showMessage(f"Extrude created (dist={dist})", 2000)

    def _open_sweep(self) -> None:
        part = self.current_part
        sketch_ids = list(part.sketches.keys()) or ["default"]
        dlg = SweepDialog(sketch_ids, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        vals = dlg.get_values()
        sid = vals["sketch_id"]
        if sid not in part.sketches:
            sid = self._ensure_default_sketch(part)
        feat = SweepFeature(
            sketch_id=sid,
            distance=vals["distance"],
            path_type=vals["path_type"],
            twist=vals.get("twist", 0.0),
            operation=vals.get("operation", "new"),
        )
        part.feature_history.add(feat.to_dict())
        self._refresh_part_in_scene(part)
        self._bind_feature_ui_to_part(part)
        self.statusBar().showMessage("Sweep feature created", 2000)

    def _open_loft(self) -> None:
        part = self.current_part
        sketch_ids = list(part.sketches.keys()) or ["default"]
        dlg = LoftDialog(sketch_ids, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        vals = dlg.get_values()
        # For simplicity use first sketch if needed; LoftFeature expects sketch ids
        sid1 = vals["sketch1"] if vals["sketch1"] in part.sketches else self._ensure_default_sketch(part)
        sid2 = vals["sketch2"] if vals["sketch2"] in part.sketches else sid1
        feat = LoftFeature(
            sketch_ids=[sid1, sid2],
            sections=vals.get("sections", 2),
            start_offset=vals.get("start_offset", 0),
            operation=vals.get("operation", "new"),
        )
        part.feature_history.add(feat.to_dict())
        self._refresh_part_in_scene(part)
        self._bind_feature_ui_to_part(part)
        self.statusBar().showMessage("Loft feature created", 2000)

    def _open_pattern(self) -> None:
        part = self.current_part
        feature_ids = [f.get("id", f"feat_{i}") for i, f in enumerate(part.feature_history.features)]
        if not feature_ids:
            feature_ids = ["none"]
        dlg = PatternDialog(feature_ids, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        vals = dlg.get_values()
        src = vals["source_feature_id"]
        feat = PatternFeature(
            source_feature_id=src,
            pattern_type=vals.get("pattern_type", "linear"),
            count=vals["count"],
            spacing=vals["spacing"],
            angle=vals.get("angle", 360.0),
        )
        part.feature_history.add(feat.to_dict())
        self._refresh_part_in_scene(part)
        self._bind_feature_ui_to_part(part)
        self.statusBar().showMessage("Pattern feature created", 2000)


def run_app() -> None:
    """Entry point for the pymodeler script."""
    import sys

    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
