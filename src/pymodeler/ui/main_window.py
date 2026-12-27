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
    QPushButton,
)

from pymodeler.core import Part, Scene, CommandStack, create_rectangle_sketch
from pymodeler.render.viewport import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.ui.sketch_editor import SketchEditorWidget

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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)
        self.scene = Scene()
        self.history = CommandStack()
        self.current_part = Part(name="Part 1")
        self.viewport = ViewportWidget(self)
        self.viewport.set_scene(self.scene)
        self.setCentralWidget(self.viewport)
        self.feature_tree = FeatureTreeWidget()
        self.feature_tree_dock = QDockWidget("Feature Tree", self)
        self.feature_tree_dock.setObjectName("feature_tree_dock")
        self.feature_tree_dock.setWidget(self.feature_tree)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.feature_tree_dock)
        self.property_panel = PropertyPanel()
        self.property_panel_dock = QDockWidget("Properties", self)
        self.property_panel_dock.setObjectName("property_panel_dock")
        self.property_panel_dock.setWidget(self.property_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.property_panel_dock)
        self.feature_tree.feature_selected.connect(self.property_panel.show_feature)
        self.feature_tree.rollback_changed.connect(self._on_feature_changed)
        self.property_panel.properties_changed.connect(self._on_feature_changed)
        self.feature_tree.open_sketch_requested.connect(self._on_open_sketch_requested)
        self._bind_feature_ui_to_part(self.current_part)
        self._create_menus()
        self._load_view_preferences()
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")

    def _create_menus(self):
        mb = self.menuBar()
        file_menu = mb.addMenu("&File")
        exit_act = QAction("E&xit", self)
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)
        create_menu = mb.addMenu("&Create")
        cube_act = QAction("Add &Cube", self)
        cube_act.triggered.connect(self.add_cube)
        create_menu.addAction(cube_act)
        # Full Create actions are wired when feature_dialogs is available
        view_menu = mb.addMenu("&View")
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
        self.highlight_edges_act.toggled.connect(self._on_highlight_edges_toggled)
        view_menu.addAction(self.highlight_edges_act)
        mfg_menu = mb.addMenu("&Manufacturing")
        stock_act = QAction("Stock Picker…", self)
        stock_act.triggered.connect(self._open_stock_picker)
        mfg_menu.addAction(stock_act)

    def _bind_feature_ui_to_part(self, part: Part) -> None:
        self.current_part = part
        self.feature_tree.set_history(part.feature_history)
        self.property_panel.set_context(part.feature_history, part.parameters)

    def _refresh_part_in_scene(self, part: Part) -> None:
        try:
            part.recompute()
        except Exception:
            pass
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
        SketchEditorDialog(sk, self).exec()
        self._on_feature_changed()

    def add_cube(self) -> None:
        from pymodeler.core.mesh import create_cube
        from pymodeler.core.scene import SceneObject
        mesh = create_cube(size=1.0, name="Cube")
        self.scene.add_object(SceneObject(name="Cube", mesh=mesh))
        self.viewport.update()
        self.status.showMessage("Added cube")

    def _on_screen_space_toggled(self, checked: bool) -> None:
        self.viewport.set_screen_space_line_width(checked)
        self._save_view_preferences()

    def _on_edge_thickness_toggled(self, checked: bool) -> None:
        self.viewport.set_edge_thickness_by_selection(checked)
        self._save_view_preferences()

    def _on_highlight_edges_toggled(self, checked: bool) -> None:
        self.viewport.set_highlight_edges(checked)
        self._save_view_preferences()

    def _load_view_preferences(self) -> None:
        settings = QSettings("PyModeler", "PyModeler")
        screen = settings.value("view/screen_space_line_width", True, type=bool)
        edge = settings.value("view/edge_thickness_by_selection", True, type=bool)
        hi = settings.value("view/highlight_edges", False, type=bool)
        self.viewport.set_screen_space_line_width(screen)
        self.viewport.set_edge_thickness_by_selection(edge)
        self.viewport.set_highlight_edges(hi)
        self.viewport.set_line_width(settings.value("view/line_width", 1.0, type=float))
        self.viewport.set_highlight_line_width(settings.value("view/highlight_line_width", 2.5, type=float))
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
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run_app())
