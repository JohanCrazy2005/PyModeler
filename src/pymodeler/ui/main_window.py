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
from pymodeler.ui.multi_setup_dialog import show_multi_setup_dialog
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


class RevolveDialog(QDialog):
    """Dialog for creating a Revolve feature."""

    def __init__(self, sketch_ids: List[str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Revolve")
        layout = QFormLayout(self)

        self.sketch_combo = QComboBox()
        self.sketch_combo.addItems(sketch_ids or ["(create default)"])
        layout.addRow("Sketch:", self.sketch_combo)

        self.angle_spin = QDoubleSpinBox()
        self.angle_spin.setRange(1.0, 360.0)
        self.angle_spin.setValue(360.0)
        layout.addRow("Angle (deg):", self.angle_spin)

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
            "angle": self.angle_spin.value(),
            "operation": self.operation_combo.currentText(),
        }


class HoleDialog(QDialog):
    """Dialog for creating a Hole feature."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Hole")
        layout = QFormLayout(self)

        self.diameter_spin = QDoubleSpinBox()
        self.diameter_spin.setRange(0.1, 100.0)
        self.diameter_spin.setValue(5.0)
        layout.addRow("Diameter:", self.diameter_spin)

        self.depth_spin = QDoubleSpinBox()
        self.depth_spin.setRange(0.1, 1000.0)
        self.depth_spin.setValue(10.0)
        layout.addRow("Depth:", self.depth_spin)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["cut", "new"])
        layout.addRow("Operation:", self.operation_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> dict:
        return {
            "diameter": self.diameter_spin.value(),
            "depth": self.depth_spin.value(),
            "operation": self.operation_combo.currentText(),
        }


class FilletDialog(QDialog):
    """Dialog for creating a Fillet feature."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Fillet")
        layout = QFormLayout(self)

        self.radius_spin = QDoubleSpinBox()
        self.radius_spin.setRange(0.01, 100.0)
        self.radius_spin.setValue(1.0)
        self.radius_spin.setSingleStep(0.1)
        layout.addRow("Radius:", self.radius_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> dict:
        return {"radius": self.radius_spin.value()}


class ChamferDialog(QDialog):
    """Dialog for creating a Chamfer feature."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Chamfer")
        layout = QFormLayout(self)

        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.01, 100.0)
        self.distance_spin.setValue(1.0)
        self.distance_spin.setSingleStep(0.1)
        layout.addRow("Distance:", self.distance_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> dict:
        return {"distance": self.distance_spin.value()}


class ShellDialog(QDialog):
    """Dialog for creating a Shell feature."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Shell")
        layout = QFormLayout(self)

        self.thickness_spin = QDoubleSpinBox()
        self.thickness_spin.setRange(0.01, 100.0)
        self.thickness_spin.setValue(1.0)
        self.thickness_spin.setSingleStep(0.1)
        layout.addRow("Thickness:", self.thickness_spin)

        self.direction_combo = QComboBox()
        self.direction_combo.addItems(["inside", "outside", "both"])
        layout.addRow("Direction:", self.direction_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> dict:
        return {
            "thickness": self.thickness_spin.value(),
            "direction": self.direction_combo.currentText(),
        }


class MainWindow(QMainWindow):
    """Primary application window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)

        self.scene = Scene()
        self.history = CommandStack()
        self.current_part: Optional[Part] = None
        self.parts: List[Part] = []

        # Central layout
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)

        # Viewport
        self.viewport = ViewportWidget(self.scene)
        splitter.addWidget(self.viewport)

        # Right panel: feature tree + properties
        right = QWidget()
        right_layout = QVBoxLayout(right)
        self.feature_tree = FeatureTreeWidget()
        self.property_panel = PropertyPanel()
        right_layout.addWidget(self.feature_tree)
        right_layout.addWidget(self.property_panel)
        splitter.addWidget(right)

        splitter.setSizes([800, 400])

        self._setup_menus()
        self.statusBar().showMessage("Ready")

    def _setup_menus(self) -> None:
        menubar = self.menuBar()

        # File
        file_menu = menubar.addMenu("&File")
        file_menu.addAction("New Part", self.new_part)
        file_menu.addAction("Exit", self.close)

        # Create
        create_menu = menubar.addMenu("&Create")
        create_menu.addAction("Cube", self.add_cube)
        create_menu.addAction("Extrude…", self.create_extrude)
        create_menu.addAction("Revolve…", self.create_revolve)
        create_menu.addAction("Hole…", self.create_hole)
        create_menu.addAction("Sweep…", self.create_sweep)
        create_menu.addAction("Loft…", self.create_loft)
        create_menu.addAction("Pattern…", self.create_pattern)
        create_menu.addAction("Fillet…", self.create_fillet)
        create_menu.addAction("Chamfer…", self.create_chamfer)
        create_menu.addAction("Shell…", self.create_shell)

        # Edit
        edit_menu = menubar.addMenu("&Edit")
        edit_menu.addAction("Undo", self.undo)

        # Manufacturing
        mfg_menu = menubar.addMenu("&Manufacturing")
        mfg_menu.addAction("Toolpath Preview…", self.show_toolpath_preview_action)
        mfg_menu.addAction("Multi-Setup Program…", self.show_multi_setup_action)
        mfg_menu.addAction("Clear Toolpath Overlay", self.clear_toolpath_overlay)

    def add_cube(self) -> None:
        mesh = create_cube(size=1.0, name="Cube")
        obj = SceneObject(mesh=mesh, name="Cube")
        self.scene.add_object(obj)
        self.viewport.update()

    def undo(self) -> None:
        if self.history.can_undo():
            self.history.undo()
            self.viewport.update()

    def new_part(self) -> None:
        part = Part(name="Part")
        self.parts.append(part)
        self.current_part = part
        self._refresh_feature_tree()
        self.statusBar().showMessage(f"Created part: {part.name}")

    def _ensure_default_sketch(self, part: Part) -> str:
        if not part.sketches:
            sk = Sketch(name="Sketch1")
            part.add_sketch(sk)
        return list(part.sketches.keys())[0]

    def _refresh_feature_tree(self) -> None:
        if self.current_part:
            self.feature_tree.set_history(self.current_part.feature_history)
            self.property_panel.set_context(
                self.current_part.feature_history, self.current_part.parameters
            )

    def create_extrude(self) -> None:
        if not self.current_part:
            self.new_part()
        dlg = ExtrudeDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            # For now, just record intent; full integration later
            self.statusBar().showMessage(f"Extrude distance={dlg.get_distance()}")

    def create_revolve(self) -> None:
        if not self.current_part:
            self.new_part()
        sketch_ids = list(self.current_part.sketches.keys()) or ["(default)"]
        dlg = RevolveDialog(sketch_ids, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            sid = vals["sketch_id"] if vals["sketch_id"] != "(default)" else self._ensure_default_sketch(self.current_part)
            from pymodeler.core.features import RevolveFeature
            feat = RevolveFeature(sketch_id=sid, angle=vals["angle"], operation=vals["operation"])
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Revolve")

    def create_hole(self) -> None:
        if not self.current_part:
            self.new_part()
        dlg = HoleDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            from pymodeler.core.features import HoleFeature
            feat = HoleFeature(diameter=vals["diameter"], depth=vals["depth"], operation=vals["operation"])
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Hole")

    def create_sweep(self) -> None:
        if not self.current_part:
            self.new_part()
        sketch_ids = list(self.current_part.sketches.keys())
        dlg = SweepDialog(sketch_ids, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            sid = vals["sketch_id"]
            if sid == "(create default)" or sid not in self.current_part.sketches:
                sid = self._ensure_default_sketch(self.current_part)
            feat = SweepFeature(
                sketch_id=sid,
                distance=vals["distance"],
                path_type=vals["path_type"],
                arc_radius=vals["arc_radius"],
                arc_sweep_angle=vals["arc_sweep_angle"],
                twist=vals["twist"],
                operation=vals["operation"],
            )
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Sweep")

    def create_loft(self) -> None:
        if not self.current_part:
            self.new_part()
        sketch_ids = list(self.current_part.sketches.keys())
        dlg = LoftDialog(sketch_ids, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            s1 = vals["sketch1"]
            s2 = vals["sketch2"]
            if s1 == "(create default)" or s1 not in self.current_part.sketches:
                s1 = self._ensure_default_sketch(self.current_part)
            if s2 == "(create default)" or s2 not in self.current_part.sketches:
                s2 = self._ensure_default_sketch(self.current_part)
            feat = LoftFeature(
                sketch_ids=[s1, s2],
                sections=vals["sections"],
                operation=vals["operation"],
            )
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Loft")

    def create_pattern(self) -> None:
        if not self.current_part:
            self.new_part()
        feature_ids = list(self.current_part.feature_history.features.keys()) if self.current_part.feature_history else []
        dlg = PatternDialog(feature_ids, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            feat = PatternFeature(
                source_feature_id=vals["source_feature_id"],
                pattern_type=vals["pattern_type"],
                count=vals["count"],
                spacing=vals["spacing"],
                operation=vals["operation"],
            )
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Pattern")

    def create_fillet(self) -> None:
        if not self.current_part:
            self.new_part()
        dlg = FilletDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            from pymodeler.core.features import FilletFeature
            feat = FilletFeature(radius=vals["radius"])
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Fillet")

    def create_chamfer(self) -> None:
        if not self.current_part:
            self.new_part()
        dlg = ChamferDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            from pymodeler.core.features import ChamferFeature
            feat = ChamferFeature(distance=vals["distance"])
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Chamfer")

    def create_shell(self) -> None:
        if not self.current_part:
            self.new_part()
        dlg = ShellDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            from pymodeler.core.features import ShellFeature
            feat = ShellFeature(thickness=vals["thickness"], direction=vals["direction"])
            self.current_part.feature_history.add(feat.to_dict())
            self._refresh_feature_tree()
            self.statusBar().showMessage("Added Shell")

    def show_toolpath_preview_action(self) -> None:
        """Open a simple toolpath preview dialog wired to the 3D viewport."""
        # Minimal demo job; later this can be driven by selected part / stock
        job = ToolpathJob(
            operation="pocket",
            width=50.0,
            height=40.0,
            depth=5.0,
            tool_diameter=6.0,
            strategy="concentric",
            name="Demo Pocket",
        )
        try:
            job.generate()
        except Exception as exc:
            self.statusBar().showMessage(f"Toolpath generation failed: {exc}")
            return
        show_toolpath_preview(job, parent=self, viewport=self.viewport)
        self.statusBar().showMessage("Toolpath preview open (use 'Show in 3D Viewport')")

    def show_multi_setup_action(self) -> None:
        """Open multi-setup program dialog and optionally preview G-code."""
        prog = show_multi_setup_dialog(self)
        if prog is not None:
            gcode = prog.generate()
            self.statusBar().showMessage(
                f"Multi-setup '{prog.name}' generated ({len(prog.entries)} jobs, {prog.estimated_length:.0f} mm)"
            )
            # Could open a simple text dialog; for now status is enough
        else:
            self.statusBar().showMessage("Multi-setup cancelled")

    def clear_toolpath_overlay(self) -> None:
        """Clear any toolpath overlay from the viewport."""
        self.viewport.clear_toolpath_overlay()
        self.statusBar().showMessage("Toolpath overlay cleared")


def run_app() -> None:
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
