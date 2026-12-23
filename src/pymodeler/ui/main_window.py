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


class SweepDialog(QDialog):
    def __init__(self, sketch_ids: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sweep")
        layout = QFormLayout(self)
        self.sketch_combo = QComboBox()
        self.sketch_combo.addItems(sketch_ids or ["default"])
        layout.addRow("Profile sketch:", self.sketch_combo)
        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 10000.0)
        self.distance_spin.setValue(10.0)
        layout.addRow("Distance:", self.distance_spin)
        self.path_combo = QComboBox()
        self.path_combo.addItems(["polyline", "arc"])
        layout.addRow("Path type:", self.path_combo)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> Dict[str, Any]:
        return {
            "sketch_id": self.sketch_combo.currentText(),
            "distance": self.distance_spin.value(),
            "path_type": self.path_combo.currentText(),
        }


class LoftDialog(QDialog):
    def __init__(self, sketch_ids: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Loft")
        layout = QFormLayout(self)
        self.s1 = QComboBox()
        self.s1.addItems(sketch_ids or ["a"])
        self.s2 = QComboBox()
        self.s2.addItems(sketch_ids or ["b"])
        layout.addRow("Section 1:", self.s1)
        layout.addRow("Section 2:", self.s2)
        self.sections_spin = QSpinBox()
        self.sections_spin.setRange(1, 20)
        self.sections_spin.setValue(2)
        layout.addRow("Sections:", self.sections_spin)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> Dict[str, Any]:
        return {
            "sketch1": self.s1.currentText(),
            "sketch2": self.s2.currentText(),
            "sections": self.sections_spin.value(),
        }


class PatternDialog(QDialog):
    def __init__(self, feature_ids: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pattern")
        layout = QFormLayout(self)
        self.source_combo = QComboBox()
        self.source_combo.addItems(feature_ids or ["feat1"])
        layout.addRow("Source feature:", self.source_combo)
        self.count_spin = QSpinBox()
        self.count_spin.setRange(2, 100)
        self.count_spin.setValue(3)
        layout.addRow("Count:", self.count_spin)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> Dict[str, Any]:
        return {
            "source_feature_id": self.source_combo.currentText(),
            "count": self.count_spin.value(),
        }


class StockPickerDialog(QDialog):
    """Dialog that lists stock mesh candidates and prepares a Boolean residual overlay.

    Supports multi-body residual: select one stock and any number of machined bodies.
    Visualization options let the user choose residual color preset and alpha.
    """

    _COLOR_PRESETS = {
        "Orange": [1.0, 0.6, 0.1],
        "Red": [0.9, 0.2, 0.2],
        "Green": [0.2, 0.8, 0.3],
        "Blue": [0.2, 0.4, 0.9],
        "Yellow": [0.95, 0.9, 0.2],
    }

    def __init__(self, objects: List[Any], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Stock Picker – Residual Overlay")
        self.setMinimumWidth(480)
        self.objects = objects
        self.candidates = list_stock_mesh_candidates(objects)
        self.result_overlay: Optional[Dict[str, Any]] = None

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Select stock model and one or more machined bodies:"))

        form = QFormLayout()
        self.stock_combo = QComboBox()
        for c in self.candidates:
            label = f"{c['name']} (stock-score {c['score']})"
            self.stock_combo.addItem(label, c)
        if not self.candidates:
            self.stock_combo.addItem("(no meshes)", None)
        form.addRow("Stock:", self.stock_combo)

        self.machined_list = QListWidget()
        self.machined_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.machined_list.setMaximumHeight(140)
        for c in self.candidates:
            label = f"{c['name']} (score {c['score']})"
            self.machined_list.addItem(label)
            self.machined_list.item(self.machined_list.count() - 1).setData(Qt.ItemDataRole.UserRole, c)
        if not self.candidates:
            self.machined_list.addItem("(no meshes)")
        form.addRow("Machined (multi):", self.machined_list)

        self.color_combo = QComboBox()
        self.color_combo.addItems(list(self._COLOR_PRESETS.keys()))
        self.color_combo.setCurrentText("Orange")
        form.addRow("Residual color:", self.color_combo)

        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.05, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setValue(0.35)
        form.addRow("Alpha:", self.alpha_spin)

        layout.addLayout(form)

        self.info_label = QLabel("Residual will be computed on OK. Ctrl/Shift-click for multi-select.")
        layout.addWidget(self.info_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _selected_machined_meshes(self) -> List[Any]:
        meshes = []
        for item in self.machined_list.selectedItems():
            data = item.data(Qt.ItemDataRole.UserRole)
            if data and isinstance(data, dict) and "mesh" in data:
                meshes.append(data["mesh"])
        return meshes

    def _accept(self) -> None:
        stock_data = self.stock_combo.currentData()
        if not stock_data or not isinstance(stock_data, dict):
            QMessageBox.warning(self, "Stock Picker", "No valid stock selected.")
            return
        stock = stock_data["mesh"]
        machined_meshes = self._selected_machined_meshes()
        if not machined_meshes:
            QMessageBox.warning(self, "Stock Picker", "Select at least one machined body.")
            return
        color = self._COLOR_PRESETS.get(self.color_combo.currentText(), [1.0, 0.6, 0.1])
        alpha = self.alpha_spin.value()
        try:
            if len(machined_meshes) == 1:
                self.result_overlay = prepare_boolean_residual_overlay(
                    stock, machined_meshes[0], color=color, alpha=alpha
                )
            else:
                self.result_overlay = prepare_multi_body_residual_overlay(
                    stock, machined_meshes, color=color, alpha=alpha
                )
            vol = self.result_overlay.get("volume", 0)
            method = self.result_overlay.get("method", "?")
            count = self.result_overlay.get("machined_count", len(machined_meshes))
            self.info_label.setText(
                f"Residual volume ≈ {vol:.2f} ({method}, {count} body/bodies)"
            )
            self.accept()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Residual Error", str(exc))


class MainWindow(QMainWindow):
    """Primary application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1100, 700)

        self.scene = Scene(name="Main Scene")
        self.history = CommandStack()
        self.viewport = ViewportWidget(self)
        self.viewport.set_scene(self.scene)
        self.setCentralWidget(self.viewport)

        self.parts: List[Part] = [Part(name="Part 1")]
        self.current_part: Optional[Part] = self.parts[0]
        self.current_assembly: Optional[Assembly] = None

        self._build_docks()
        self._build_menus()
        self._build_status()
        self._sync_feature_tree()

    # ------------------------------------------------------------------ docks
    def _build_docks(self) -> None:
        self.feature_tree = FeatureTreeWidget()
        tree_dock = QDockWidget("Feature Tree", self)
        tree_dock.setWidget(self.feature_tree)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, tree_dock)

        self.property_panel = PropertyPanel()
        prop_dock = QDockWidget("Properties", self)
        prop_dock.setWidget(self.property_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, prop_dock)

        # Wire selection → property panel
        self.feature_tree.feature_selected.connect(self.property_panel.show_feature)

        # Parts list (simple dock)
        self.part_list = QListWidget()
        self.part_list.itemClicked.connect(self._on_part_list_clicked)
        part_dock = QDockWidget("Parts", self)
        part_dock.setWidget(self.part_list)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, part_dock)
        self._refresh_part_list()

        # Status unit updates from property panel
        if hasattr(self.property_panel, "unit_combo"):
            self.property_panel.unit_combo.currentIndexChanged.connect(self._update_status_unit)

    def _refresh_part_list(self) -> None:
        self.part_list.clear()
        for p in self.parts:
            self.part_list.addItem(p.name)
        if self.current_part and self.current_part in self.parts:
            idx = self.parts.index(self.current_part)
            self.part_list.setCurrentRow(idx)

    def _on_part_list_clicked(self, item) -> None:
        name = item.text()
        for p in self.parts:
            if p.name == name:
                self._switch_to_part(p)
                break

    def _sync_feature_tree(self) -> None:
        if self.current_part:
            self.feature_tree.set_history(self.current_part.feature_history)
            self.property_panel.set_context(self.current_part.feature_history, None)

    # ------------------------------------------------------------------ menus
    def _build_menus(self) -> None:
        menubar = self.menuBar()

        # File
        file_menu = menubar.addMenu("&File")
        quit_act = QAction("Quit", self)
        quit_act.triggered.connect(self.close)
        file_menu.addAction(quit_act)

        # Create
        create_menu = menubar.addMenu("&Create")
        create_menu.addAction("Cube", self.add_cube)
        create_menu.addAction("Extrude…", self._show_extrude)
        create_menu.addAction("Sweep…", self._show_sweep)
        create_menu.addAction("Loft…", self._show_loft)
        create_menu.addAction("Pattern…", self._show_pattern)

        # Assembly
        assy_menu = menubar.addMenu("&Assembly")
        assy_menu.addAction("New Assembly from Parts", self._new_assembly_from_parts)

        # Manufacturing
        mfg_menu = menubar.addMenu("&Manufacturing")
        mfg_menu.addAction("Stock Picker…", self._open_stock_picker)
        mfg_menu.addAction("Show Non-Rect Residual Overlay…", lambda: None)

        # View
        view_menu = menubar.addMenu("&View")
        view_menu.addAction("Neutral Lighting", lambda: self.viewport.set_lighting_preset("neutral"))
        view_menu.addAction("Studio Lighting", lambda: self.viewport.set_lighting_preset("studio"))
        view_menu.addAction("Outdoor Lighting", lambda: self.viewport.set_lighting_preset("outdoor"))
        view_menu.addAction("Flat Lighting", lambda: self.viewport.set_lighting_preset("flat"))
        view_menu.addSeparator()

        # Line-path visual options (wired from ViewportWidget)
        self._act_screen_space = QAction("Screen-space line width", self)
        self._act_screen_space.setCheckable(True)
        self._act_screen_space.setChecked(True)
        self._act_screen_space.toggled.connect(self._toggle_screen_space_line_width)
        view_menu.addAction(self._act_screen_space)

        self._act_edge_thickness = QAction("Edge thickness by selection", self)
        self._act_edge_thickness.setCheckable(True)
        self._act_edge_thickness.setChecked(True)
        self._act_edge_thickness.toggled.connect(self._toggle_edge_thickness_by_selection)
        view_menu.addAction(self._act_edge_thickness)

        self._act_highlight_edges = QAction("Highlight edges", self)
        self._act_highlight_edges.setCheckable(True)
        self._act_highlight_edges.setChecked(False)
        self._act_highlight_edges.toggled.connect(self._toggle_highlight_edges)
        view_menu.addAction(self._act_highlight_edges)

        view_menu.addSeparator()
        view_menu.addAction("Set base line width…", self._set_base_line_width)
        view_menu.addAction("Set highlight line width…", self._set_highlight_line_width)

    def _build_status(self) -> None:
        self.setStatusBar(QStatusBar())
        self._update_status_unit()

    def _update_status_unit(self, *_args) -> None:
        unit = "mm"
        if hasattr(self.property_panel, "display_unit"):
            unit = self.property_panel.display_unit
        elif hasattr(self.property_panel, "unit_combo"):
            unit = "in" if self.property_panel.unit_combo.currentIndex() == 1 else "mm"
        label = "millimeters" if unit == "mm" else "inches"
        self.statusBar().showMessage(f"Display units: {label} ({unit})")

    # ------------------------------------------------------------------ actions
    def add_cube(self) -> None:
        mesh = create_cube(size=1.0, name="Cube")
        obj = SceneObject(name="Cube", mesh=mesh)
        self.scene.add_object(obj)
        self.viewport.set_scene(self.scene)
        self.viewport.update()

    def undo(self) -> None:
        self.history.undo()
        self.viewport.update()

    def _new_part(self) -> None:
        n = len(self.parts) + 1
        part = Part(name=f"Part {n}")
        self.parts.append(part)
        self._switch_to_part(part)
        self._refresh_part_list()

    def _switch_to_part(self, part: Part) -> None:
        self.current_part = part
        self._sync_feature_tree()
        self._refresh_part_list()

    def _new_assembly_from_parts(self) -> None:
        if len(self.parts) < 2:
            QMessageBox.information(self, "Assembly", "Need at least two parts.")
            return
        assy = Assembly(name="Assembly")
        for i, p in enumerate(self.parts):
            grounded = i == 0
            assy.add_instance(p, name=p.name, grounded=grounded)
        self.current_assembly = assy

    def _ensure_default_sketch(self, part: Part) -> str:
        if not part.sketches:
            sk = Sketch(name="Sketch1")
            part.sketches[sk.id] = sk
            return sk.id
        return next(iter(part.sketches))

    def _show_extrude(self) -> None:
        dlg = ExtrudeDialog(parent=self)
        if dlg.exec():
            # Minimal: just record intent; real feature add is UI-only here
            pass

    def _show_sweep(self) -> None:
        ids = list(self.current_part.sketches.keys()) if self.current_part else []
        dlg = SweepDialog(ids, parent=self)
        dlg.exec()

    def _show_loft(self) -> None:
        ids = list(self.current_part.sketches.keys()) if self.current_part else []
        dlg = LoftDialog(ids, parent=self)
        dlg.exec()

    def _show_pattern(self) -> None:
        ids = []
        if self.current_part:
            ids = [f.get("id", f"f{i}") for i, f in enumerate(self.current_part.feature_history.features)]
        dlg = PatternDialog(ids, parent=self)
        dlg.exec()

    def _open_stock_picker(self) -> None:
        """Open stock picker using scene objects (or synthetic candidates)."""
        candidates_src = list(self.scene.objects)
        # Also consider current part body if present
        if self.current_part and getattr(self.current_part, "_body", None):
            class _Wrap:
                def __init__(self, m, n):
                    self.mesh = m
                    self.name = n
            candidates_src.append(_Wrap(self.current_part._body, self.current_part.name))
        dlg = StockPickerDialog(candidates_src, parent=self)
        if dlg.exec() and dlg.result_overlay:
            overlay = dlg.result_overlay
            mesh = overlay.get("mesh")
            if mesh is not None:
                self.viewport.add_residual_overlay(
                    mesh,
                    color=overlay.get("residual_color"),
                    alpha=overlay.get("residual_alpha", 0.35),
                )
            self.statusBar().showMessage(
                f"Residual overlay ready: vol={overlay.get('volume', 0):.2f} "
                f"method={overlay.get('method')}",
                5000,
            )

    # ------------------------------------------------------------------ line-path menu actions
    def _toggle_screen_space_line_width(self, checked: bool) -> None:
        self.viewport.set_screen_space_line_width(checked)
        self.viewport.update()
        self.statusBar().showMessage(
            f"Screen-space line width: {'on' if checked else 'off'}", 3000
        )

    def _toggle_edge_thickness_by_selection(self, checked: bool) -> None:
        self.viewport.set_edge_thickness_by_selection(checked)
        self.viewport.update()
        self.statusBar().showMessage(
            f"Edge thickness by selection: {'on' if checked else 'off'}", 3000
        )

    def _toggle_highlight_edges(self, checked: bool) -> None:
        self.viewport.set_highlight_edges(checked)
        self.viewport.update()
        self.statusBar().showMessage(
            f"Edge highlighting: {'on' if checked else 'off'}", 3000
        )

    def _set_base_line_width(self) -> None:
        val, ok = QInputDialog.getDouble(
            self, "Base line width", "Width:", self.viewport.line_width, 0.5, 10.0, 1
        )
        if ok:
            self.viewport.set_line_width(val)
            self.viewport.update()
            self.statusBar().showMessage(f"Base line width set to {val}", 3000)

    def _set_highlight_line_width(self) -> None:
        val, ok = QInputDialog.getDouble(
            self, "Highlight line width", "Width:",
            self.viewport.highlight_line_width, 0.5, 20.0, 1
        )
        if ok:
            self.viewport.set_highlight_line_width(val)
            self.viewport.update()
            self.statusBar().showMessage(f"Highlight line width set to {val}", 3000)


def run_app() -> int:
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    return app.exec()
