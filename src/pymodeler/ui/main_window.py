"""Main application window for PyModeler.

Provides the primary UI shell: viewport, feature tree, property panel,
menus for creating features, viewing options, and manufacturing helpers.
"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QDockWidget,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QVBoxLayout,
    QWidget,
    QComboBox,
)

from pymodeler.core import (
    Part,
    Scene,
    CommandStack,
    Mesh,
    ExtrudeMeshCommand,
    create_rectangle_sketch,
)
from pymodeler.render.viewport import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.ui.sketch_editor import SketchEditorWidget


class ExtrudeDialog(QDialog):
    """Simple dialog for extrude parameters (legacy mesh extrude)."""

    def __init__(self, parent=None, default_distance: float = 1.0):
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

        buttons = QHBoxLayout()
        ok = QPushButton("OK")
        ok.clicked.connect(self.accept)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(ok)
        buttons.addWidget(cancel)
        layout.addRow(buttons)

    def get_distance(self) -> float:
        return self.distance_spin.value()

    def get_direction(self) -> Optional[list]:
        text = self.axis_combo.currentText()
        if text == "X Axis":
            return [1.0, 0.0, 0.0]
        if text == "Y Axis":
            return [0.0, 1.0, 0.0]
        if text == "Z Axis":
            return [0.0, 0.0, 1.0]
        return None


class SketchEditorDialog(QDialog):
    """Modal dialog wrapping SketchEditorWidget."""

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


class MainWindow(QMainWindow):
    """Primary application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)

        # Core data
        self.scene = Scene()
        self.history = CommandStack()
        self.current_part = Part(name="Part 1")
        # Scene starts empty; parts are added as objects when they have bodies

        # Viewport
        self.viewport = ViewportWidget(self)
        self.viewport.set_scene(self.scene)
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

        # Wire signals
        self.feature_tree.feature_selected.connect(self.property_panel.show_feature)
        self.feature_tree.rollback_changed.connect(self._on_feature_changed)
        self.property_panel.properties_changed.connect(self._on_feature_changed)
        self.feature_tree.open_sketch_requested.connect(self._on_open_sketch_requested)

        self._bind_feature_ui_to_part(self.current_part)

        # Menus
        self._create_menus()
        self._load_view_preferences()

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")

    def _create_menus(self):
        menubar = self.menuBar()

        # File
        file_menu = menubar.addMenu("&File")
        exit_act = QAction("E&xit", self)
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        # Create
        create_menu = menubar.addMenu("&Create")
        cube_act = QAction("Add &Cube", self)
        cube_act.triggered.connect(self.add_cube)
        create_menu.addAction(cube_act)

        # View
        view_menu = menubar.addMenu("&View")
        self.screen_space_act = QAction("Screen-space line width", self)
        self.screen_space_act.setCheckable(True)
        self.screen_space_act.setChecked(True)
        self.screen_space_act.toggled.connect(self._on_screen_space_toggled)
        view_menu.addAction(self.screen_space_act)

        self.edge_thickness_act = QAction("Edge thickness by selection", self)
        self.edge_thickness_act.setCheckable(True)
        self.edge_thickness_act.setChecked(True)
        self.edge_thickness_act.toggled.connect(self._on_edge_thickness_toggled)
        view_menu.addAction(self.edge_thickness_act)

        self.highlight_edges_act = QAction("Highlight edges", self)
        self.highlight_edges_act.setCheckable(True)
        self.highlight_edges_act.setChecked(False)
        self.highlight_edges_act.toggled.connect(self._on_highlight_edges_toggled)
        view_menu.addAction(self.highlight_edges_act)

        view_menu.addSeparator()
        base_width_act = QAction("Set base line width…", self)
        base_width_act.triggered.connect(self._set_base_line_width)
        view_menu.addAction(base_width_act)

        hi_width_act = QAction("Set highlight line width…", self)
        hi_width_act.triggered.connect(self._set_highlight_line_width)
        view_menu.addAction(hi_width_act)

        # Manufacturing (stub)
        mfg_menu = menubar.addMenu("&Manufacturing")
        stock_act = QAction("Stock Picker…", self)
        stock_act.triggered.connect(self._open_stock_picker)
        mfg_menu.addAction(stock_act)

    def _bind_feature_ui_to_part(self, part: Part) -> None:
        self.current_part = part
        self.feature_tree.set_history(part.feature_history)
        self.property_panel.set_context(part.feature_history, part.parameters)

    def _refresh_part_in_scene(self, part: Part) -> None:
        # Recompute and update scene if possible
        body = part.recompute()
        # For now just ensure viewport updates
        self.viewport.update()

    def _on_feature_changed(self) -> None:
        self._refresh_part_in_scene(self.current_part)
        self.feature_tree.refresh()
        self.status.showMessage("Feature updated")

    def _on_open_sketch_requested(self, sketch_id: str) -> None:
        sk = self.current_part.sketches.get(sketch_id)
        if sk is None:
            self.status.showMessage(f"Sketch {sketch_id} not found")
            return
        dlg = SketchEditorDialog(sk, self)
        dlg.exec()
        # After edit, recompute
        self._on_feature_changed()

    def add_cube(self) -> None:
        """Add a simple cube mesh to the scene (legacy direct modeling)."""
        from pymodeler.core.mesh import create_cube
        from pymodeler.core.scene import SceneObject
        mesh = create_cube(size=1.0, name="Cube")
        obj = SceneObject(name="Cube", mesh=mesh)
        self.scene.add_object(obj)
        self.viewport.update()
        self.status.showMessage("Added cube")

    def undo(self) -> None:
        if self.history.can_undo():
            self.history.undo()
            self.viewport.update()

    def redo(self) -> None:
        if self.history.can_redo():
            self.history.redo()
            self.viewport.update()

    # View preference handlers
    def _on_screen_space_toggled(self, checked: bool) -> None:
        self.viewport.set_screen_space_line_width(checked)
        self._save_view_preferences()

    def _on_edge_thickness_toggled(self, checked: bool) -> None:
        self.viewport.set_edge_thickness_by_selection(checked)
        self._save_view_preferences()

    def _on_highlight_edges_toggled(self, checked: bool) -> None:
        self.viewport.set_highlight_edges(checked)
        self._save_view_preferences()

    def _set_base_line_width(self) -> None:
        from PyQt6.QtWidgets import QInputDialog
        val, ok = QInputDialog.getDouble(
            self, "Base Line Width", "Width:", self.viewport.line_width, 0.5, 20.0, 1
        )
        if ok:
            self.viewport.set_line_width(val)
            self._save_view_preferences()

    def _set_highlight_line_width(self) -> None:
        from PyQt6.QtWidgets import QInputDialog
        val, ok = QInputDialog.getDouble(
            self, "Highlight Line Width", "Width:", self.viewport.highlight_line_width, 0.5, 20.0, 1
        )
        if ok:
            self.viewport.set_highlight_line_width(val)
            self._save_view_preferences()

    def _load_view_preferences(self) -> None:
        settings = QSettings("PyModeler", "PyModeler")
        screen = settings.value("view/screen_space_line_width", True, type=bool)
        edge = settings.value("view/edge_thickness_by_selection", True, type=bool)
        hi = settings.value("view/highlight_edges", False, type=bool)
        lw = settings.value("view/line_width", 1.0, type=float)
        hlw = settings.value("view/highlight_line_width", 2.5, type=float)

        self.viewport.set_screen_space_line_width(screen)
        self.viewport.set_edge_thickness_by_selection(edge)
        self.viewport.set_highlight_edges(hi)
        self.viewport.set_line_width(lw)
        self.viewport.set_highlight_line_width(hlw)

        self.screen_space_act.setChecked(screen)
        self.edge_thickness_act.setChecked(edge)
        self.highlight_edges_act.setChecked(hi)

    def _save_view_preferences(self) -> None:
        settings = QSettings("PyModeler", "PyModeler")
        settings.setValue("view/screen_space_line_width", self.viewport.screen_space_line_width)
        settings.setValue("view/edge_thickness_by_selection", self.viewport.edge_thickness_by_selection)
        settings.setValue("view/highlight_edges", self.viewport.highlight_edges)
        settings.setValue("view/line_width", self.viewport.line_width)
        settings.setValue("view/highlight_line_width", self.viewport.highlight_line_width)
        settings.sync()

    def _open_stock_picker(self) -> None:
        self.status.showMessage("Stock picker not yet fully implemented")
        QMessageBox.information(self, "Stock Picker", "Stock picker dialog coming soon.")


def run_app() -> int:
    """Launch the application."""
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run_app())
