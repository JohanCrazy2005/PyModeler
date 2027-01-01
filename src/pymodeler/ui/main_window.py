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
    QHBoxLayout,
    QPushButton,
    QComboBox,
    QListWidget,
    QLabel,
    QDoubleSpinBox,
    QFormLayout,
    QDialogButtonBox,
)

from pymodeler.core import Part, Scene, CommandStack, create_rectangle_sketch
from pymodeler.render.viewport import ViewportWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.ui.sketch_editor import SketchEditorWidget
from pymodeler.ui.shop_drawing_dialog import ShopDrawingExportDialog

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


class StockPickerDialog(QDialog):
    """Dialog to pick stock and machined bodies, compute residual overlay for visualization.

    Supports multi-body machined selection, residual color/alpha, and volume threshold filtering.
    """

    _COLORS = {
        "Orange": [1.0, 0.6, 0.1],
        "Red": [0.9, 0.2, 0.2],
        "Blue": [0.2, 0.4, 0.9],
    }

    def __init__(self, objects: List, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Stock Picker — Residual Overlay")
        self.objects = list(objects)
        self.result_overlay = None

        # Prefer stock-named items first in the combo
        named = [(getattr(o, "name", "Object") or "Object", o) for o in self.objects]
        named.sort(key=lambda x: (0 if "stock" in x[0].lower() else 1, x[0].lower()))
        self._sorted = named

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.stock_combo = QComboBox()
        for name, _ in self._sorted:
            self.stock_combo.addItem(name)
        form.addRow("Stock body:", self.stock_combo)

        self.machined_list = QListWidget()
        self.machined_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for name, _ in self._sorted:
            self.machined_list.addItem(name)
        form.addRow("Machined bodies:", self.machined_list)

        self.color_combo = QComboBox()
        self.color_combo.addItems(list(self._COLORS.keys()))
        self.color_combo.setCurrentText("Orange")
        form.addRow("Residual color:", self.color_combo)

        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.0, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setValue(0.35)
        form.addRow("Alpha:", self.alpha_spin)

        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.0, 1e9)
        self.threshold_spin.setDecimals(1)
        self.threshold_spin.setValue(0.0)
        self.threshold_spin.setSpecialValueText("None")
        form.addRow("Min residual volume:", self.threshold_spin)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(420, 360)

    def _accept(self) -> None:
        from pymodeler.core.toolpath import compute_residual_against_stock
        from pymodeler.core.mesh import Mesh

        idx = self.stock_combo.currentIndex()
        if idx < 0 or not self._sorted:
            self.reject()
            return
        stock_obj = self._sorted[idx][1]
        stock_mesh = getattr(stock_obj, "mesh", None)
        if stock_mesh is None:
            self.reject()
            return

        selected_items = self.machined_list.selectedItems()
        machined_meshes = []
        for item in selected_items:
            # Find matching object (skip the stock itself if selected)
            for name, obj in self._sorted:
                if name == item.text() and obj is not stock_obj:
                    m = getattr(obj, "mesh", None)
                    if m is not None:
                        machined_meshes.append(m)
                    break

        if not machined_meshes:
            # Fallback: use a simple cube difference if no selection
            from pymodeler.core import create_cube
            machined_meshes = [create_cube(size=15.0)]

        color = self._COLORS.get(self.color_combo.currentText(), [1.0, 0.6, 0.1])
        alpha = float(self.alpha_spin.value())
        threshold = float(self.threshold_spin.value()) if self.threshold_spin.value() > 0 else None

        try:
            residual = compute_residual_against_stock(stock_mesh, machined_meshes, min_volume=threshold)
            self.result_overlay = {
                "mesh": residual,
                "residual_color": color,
                "residual_alpha": alpha,
                "volume": getattr(residual, "volume", 0.0),
                "method": "mesh",
                "filtered": threshold is not None,
            }
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Residual error", str(e))
            self.reject()
            return
        self.accept()


class PreferencesDialog(QDialog):
    """Simple preferences dialog for viewport line widths."""

    def __init__(self, parent=None, line_width: float = 1.0, highlight_line_width: float = 2.5):
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.line_width_spin = QDoubleSpinBox()
        self.line_width_spin.setRange(0.5, 20.0)
        self.line_width_spin.setSingleStep(0.5)
        self.line_width_spin.setValue(float(line_width))
        form.addRow("Line width:", self.line_width_spin)
        self.highlight_width_spin = QDoubleSpinBox()
        self.highlight_width_spin.setRange(0.5, 40.0)
        self.highlight_width_spin.setSingleStep(0.5)
        self.highlight_width_spin.setValue(float(highlight_line_width))
        form.addRow("Highlight line width:", self.highlight_width_spin)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(320, 160)

    def get_line_width(self) -> float:
        return float(self.line_width_spin.value())

    def get_highlight_line_width(self) -> float:
        return float(self.highlight_width_spin.value())


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)
        self.scene = Scene()
        self.history = CommandStack()
        self.current_part = Part(name="Part 1")
        self.parts: List[Part] = [self.current_part]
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
        create_menu.addSeparator()

        # Feature creation actions (require feature_dialogs)
        if ExtrudeDialog is not None:
            extrude_act = QAction("&Extrude…", self)
            extrude_act.triggered.connect(self._create_extrude)
            create_menu.addAction(extrude_act)
            revolve_act = QAction("&Revolve…", self)
            revolve_act.triggered.connect(self._create_revolve)
            create_menu.addAction(revolve_act)
            sweep_act = QAction("&Sweep…", self)
            sweep_act.triggered.connect(self._create_sweep)
            create_menu.addAction(sweep_act)
            loft_act = QAction("&Loft…", self)
            loft_act.triggered.connect(self._create_loft)
            create_menu.addAction(loft_act)
            pattern_act = QAction("&Pattern…", self)
            pattern_act.triggered.connect(self._create_pattern)
            create_menu.addAction(pattern_act)
            hole_act = QAction("&Hole…", self)
            hole_act.triggered.connect(self._create_hole)
            create_menu.addAction(hole_act)
            fillet_act = QAction("F&illet…", self)
            fillet_act.triggered.connect(self._create_fillet)
            create_menu.addAction(fillet_act)
            chamfer_act = QAction("&Chamfer…", self)
            chamfer_act.triggered.connect(self._create_chamfer)
            create_menu.addAction(chamfer_act)
            shell_act = QAction("S&hell…", self)
            shell_act.triggered.connect(self._create_shell)
            create_menu.addAction(shell_act)

        view_menu = mb.addMenu("&View")
        prefs_act = QAction("&Preferences…", self)
        prefs_act.triggered.connect(self._open_preferences)
        view_menu.addAction(prefs_act)
        view_menu.addSeparator()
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
        joinery_act = QAction("Joinery Rules…", self)
        joinery_act.triggered.connect(self._open_joinery_rules)
        mfg_menu.addAction(joinery_act)
        nesting_act = QAction("Nesting Preview…", self)
        nesting_act.triggered.connect(self._open_nesting_preview)
        mfg_menu.addAction(nesting_act)
        shop_act = QAction("Shop Drawing Export…", self)
        shop_act.triggered.connect(self._open_shop_drawing_export)
        mfg_menu.addAction(shop_act)
        multi_act = QAction("Multi-Setup Program…", self)
        multi_act.triggered.connect(self._open_multi_setup)
        mfg_menu.addAction(multi_act)

    def _bind_feature_ui_to_part(self, part: Part) -> None:
        self.current_part = part
        if part not in self.parts:
            self.parts.append(part)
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
        # Collect scene objects that have meshes (or synthetic from current part if empty)
        objs = list(self.scene.objects)
        if not objs and self.current_part is not None:
            # Provide a fallback stock/machined pair for quick residual preview
            from pymodeler.core import create_stock_box, create_cube
            stock = create_stock_box(50.0, 40.0, 20.0, name="DefaultStock")
            pocket = create_cube(size=15.0, name="SamplePocket")
            class _Obj:
                def __init__(self, m, n):
                    self.mesh = m
                    self.name = n
            objs = [_Obj(stock, "DefaultStock"), _Obj(pocket, "SamplePocket")]

        dlg = StockPickerDialog(objs, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_overlay is not None:
            ov = dlg.result_overlay
            mesh = ov.get("mesh")
            if mesh is not None:
                self.viewport.set_residual_overlay(
                    mesh,
                    color=tuple(ov.get("residual_color", [1.0, 0.6, 0.1])),
                    alpha=ov.get("residual_alpha", 0.35),
                    name="Residual",
                    volume=ov.get("volume"),
                    wireframe=True,
                )
                self.viewport.update()
            vol = ov.get("volume", 0.0)
            method = ov.get("method", "?")
            filt = " (filtered)" if ov.get("filtered") else ""
            self.status.showMessage(f"Residual overlay: vol={vol:.2f} method={method}{filt}")
        else:
            self.status.showMessage("Stock picker cancelled")

    def _ensure_sketch(self) -> str:
        """Return an existing sketch id or create a simple rectangle sketch."""
        if self.current_part.sketches:
            return next(iter(self.current_part.sketches))
        from pymodeler.core import create_rectangle_sketch
        sk = create_rectangle_sketch(width=50.0, height=30.0, name="Sketch 1")
        self.current_part.add_sketch(sk)
        return sk.id

    def _add_feature_from_dialog(self, dialog_cls, feature_cls, title: str, sketch_needed: bool = True) -> None:
        sketch_ids = list(self.current_part.sketches.keys()) if sketch_needed else []
        if sketch_needed and not sketch_ids:
            sketch_ids = [self._ensure_sketch()]
        dlg = dialog_cls(sketch_ids=sketch_ids, parent=self) if sketch_needed else dialog_cls(parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            self.status.showMessage(f"{title} cancelled")
            return
        vals = dlg.get_values()
        try:
            feat = feature_cls.from_dict(vals) if hasattr(feature_cls, "from_dict") else feature_cls(**vals)
            self.current_part.add_feature(feat)
            self._on_feature_changed()
            self.status.showMessage(f"{title} created")
        except Exception as e:
            QMessageBox.critical(self, "Feature error", str(e))

    def _create_extrude(self) -> None:
        from pymodeler.core.features_core_a import ExtrudeFeature
        self._add_feature_from_dialog(ExtrudeDialog, ExtrudeFeature, "Extrude")

    def _create_revolve(self) -> None:
        from pymodeler.core.features_core_b import RevolveFeature
        self._add_feature_from_dialog(RevolveDialog, RevolveFeature, "Revolve")

    def _create_sweep(self) -> None:
        from pymodeler.core.features_more import SweepFeature
        self._add_feature_from_dialog(SweepDialog, SweepFeature, "Sweep")

    def _create_loft(self) -> None:
        from pymodeler.core.features_more import LoftFeature
        self._add_feature_from_dialog(LoftDialog, LoftFeature, "Loft")

    def _create_pattern(self) -> None:
        from pymodeler.core.features_more import PatternFeature
        feature_ids = [f.get("id", "") for f in self.current_part.feature_history.features]
        dlg = PatternDialog(feature_ids=feature_ids, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        vals = dlg.get_values()
        try:
            feat = PatternFeature.from_dict(vals)
            self.current_part.add_feature(feat)
            self._on_feature_changed()
            self.status.showMessage("Pattern created")
        except Exception as e:
            QMessageBox.critical(self, "Feature error", str(e))

    def _create_hole(self) -> None:
        from pymodeler.core.features_core_b import HoleFeature
        self._add_feature_from_dialog(HoleDialog, HoleFeature, "Hole", sketch_needed=False)

    def _create_fillet(self) -> None:
        from pymodeler.core.features_more import FilletFeature
        self._add_feature_from_dialog(FilletDialog, FilletFeature, "Fillet", sketch_needed=False)

    def _create_chamfer(self) -> None:
        from pymodeler.core.features_more import ChamferFeature
        self._add_feature_from_dialog(ChamferDialog, ChamferFeature, "Chamfer", sketch_needed=False)

    def _create_shell(self) -> None:
        from pymodeler.core.shell_feature import ShellFeature
        self._add_feature_from_dialog(ShellDialog, ShellFeature, "Shell", sketch_needed=False)

    def _open_joinery_rules(self) -> None:
        from pymodeler.ui.joinery_dialog import JoineryRulesDialog
        dlg = JoineryRulesDialog(parent=self)
        dlg.exec()
        self.status.showMessage("Joinery rules closed")

    def _open_nesting_preview(self) -> None:
        from pymodeler.core.nesting import NestingJob
        from pymodeler.ui.nesting_preview import show_nesting_preview
        # Simple demo job from current part AABB or a default rectangle
        job = NestingJob(name="Current Part Nesting", sheet_width=2440.0, sheet_height=1220.0)
        body = self.current_part.body
        if body is not None:
            aabb = body.get_aabb()
            if aabb:
                w = max(aabb[1][0] - aabb[0][0], 10.0)
                h = max(aabb[1][1] - aabb[0][1], 10.0)
                job.add_part(name=self.current_part.name, width=w, height=h, quantity=1)
        else:
            job.add_part(name="Demo Panel", width=600.0, height=400.0, quantity=2)
        show_nesting_preview(job, parent=self)
        self.status.showMessage("Nesting preview closed")

    def _open_shop_drawing_export(self) -> None:
        dlg = ShopDrawingExportDialog(self.current_part, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            path = dlg.get_output_path()
            self.status.showMessage(f"Shop drawing exported to {path}" if path else "Shop drawing exported")
        else:
            self.status.showMessage("Shop drawing export cancelled")

    def _open_multi_setup(self) -> None:
        from pymodeler.ui.multi_setup_dialog import show_multi_setup_dialog
        prog = show_multi_setup_dialog(self)
        if prog is not None:
            gcode = prog.generate()
            self.status.showMessage(f"Multi-setup program generated ({len(gcode.splitlines())} lines)")
        else:
            self.status.showMessage("Multi-setup program cancelled")


    def _open_preferences(self) -> None:
        dlg = PreferencesDialog(
            self,
            line_width=self.viewport.line_width,
            highlight_line_width=self.viewport.highlight_line_width,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.viewport.set_line_width(dlg.get_line_width())
            self.viewport.set_highlight_line_width(dlg.get_highlight_line_width())
            self._save_view_preferences()
            self.viewport.update()
            self.status.showMessage("Preferences updated")
        else:
            self.status.showMessage("Preferences cancelled")


def run_app() -> int:
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run_app())
