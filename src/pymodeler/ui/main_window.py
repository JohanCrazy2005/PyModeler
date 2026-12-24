"""Main application window for PyModeler.

Provides the primary UI shell: menus (File, Edit, View, Manufacturing),
viewport, scene, parts, history, and dialogs for extrude and stock picking.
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
)
from pymodeler.render.viewport import ViewportWidget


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

        # Default part
        class _Part:
            def __init__(self, name):
                self.name = name

        self.parts.append(_Part("Part 1"))

        self.viewport = ViewportWidget(self)
        self.viewport.set_scene(self.scene)
        self.setCentralWidget(self.viewport)

        self._build_menus()
        self._load_view_preferences()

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
                f"Line widths updated: base={lw}, highlight={hlw}", 2500
            )

    # ------------------------------------------------------------------ actions
    def _new_scene(self) -> None:
        self.scene = Scene(name="Main Scene")
        self.viewport.set_scene(self.scene)
        self.history = CommandStack()
        self.viewport.update()

    def add_cube(self) -> None:
        mesh = create_cube(size=2.0, name="Cube")
        from pymodeler.core import SceneObject

        obj = SceneObject(name="Cube", mesh=mesh)
        self.scene.add_object(obj)
        self.viewport.update()

    def undo(self) -> None:
        if self.history.can_undo():
            self.history.undo()
            self.viewport.update()

    def _open_stock_picker(self) -> None:
        objs = list(self.scene.objects)
        dlg = StockPickerDialog(objs, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_overlay:
            ov = dlg.result_overlay
            mesh = ov.get("mesh")
            if mesh is not None:
                self.viewport.set_residual_overlay(
                    mesh,
                    color=ov.get("residual_color"),
                    alpha=ov.get("residual_alpha", 0.35),
                    name="Residual",
                    volume=ov.get("volume"),
                )
            self.statusBar().showMessage(
                f"Residual overlay ready (vol={ov.get('volume', 0):.2f})", 3000
            )


def run_app() -> None:
    """Entry point for the pymodeler script."""
    import sys

    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
