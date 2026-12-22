"""Main application window for PyModeler.

Minimal but complete enough to remain runnable, with Manufacturing menu
exposing toolpath, multi-setup, flat-pattern, and joinery actions.
"""

from __future__ import annotations

import sys
from typing import Optional

from PyQt6.QtWidgets import QApplication, QMainWindow, QMenuBar, QMessageBox, QWidget, QDockWidget, QDialog, QVBoxLayout, QFormLayout, QDoubleSpinBox, QTextEdit, QPushButton, QHBoxLayout, QLabel, QComboBox

from pymodeler.core.toolpath import ToolpathJob, MultiSetupProgram, create_rough_finish_pair, compute_residual_mesh
from pymodeler.ui.toolpath_preview import show_toolpath_preview
from pymodeler.ui.multi_setup_dialog import MultiSetupDialog
from pymodeler.ui.branched_flat_pattern_dialog import BranchedFlatPatternDialog
from pymodeler.ui.contour_flange_flat_pattern_dialog import ContourFlangeFlatPatternDialog
from pymodeler.ui.joinery_dialog import JoineryRulesDialog
from pymodeler.render.viewport import ViewportWidget
from pymodeler.core.sketch import Sketch, plane_from_face, create_sketch_on_plane, extract_open_polyline, extract_polyline_from_mesh_edges, extract_face_loop_polyline, find_face_edge_index
from pymodeler.core.part import Part
from pymodeler.ui.sketch_editor import SketchEditorWidget
from pymodeler.ui.feature_tree import FeatureTreeWidget, PropertyPanel
from pymodeler.core.flange_feature import ContourFlangeFeature
from pymodeler.io.shop_drawing import export_part_shop_drawing, shop_drawing_summary
from pymodeler.io.step import export_mesh_to_step, choose_mesh_for_step_export
from pymodeler.core.mesh import create_cube
from PyQt6.QtWidgets import QFileDialog
from pymodeler.core.display_units import get_display_unit, set_display_unit, to_display, from_display, unit_suffix
from pymodeler.core.sheet_metal_brep import (
    get_brep_status,
    build_folded_linear_chain_sweep,
    is_cadquery_available,
    make_flat_preview_mesh,
    make_shaped_flat_preview_mesh,
    make_multi_body_shaped_flat_preview_meshes,
)
from pymodeler.core.scene import Scene, SceneObject


def parse_polyline_points(text: str) -> list:
    """Parse lines of 'x y z' (or comma-separated) into a list of [x, y, z] points."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    points = []
    for ln in lines:
        parts = ln.replace(",", " ").split()
        if len(parts) >= 3:
            try:
                points.append([float(parts[0]), float(parts[1]), float(parts[2])])
            except ValueError:
                continue
    return points


class ContourFlangeDialog(QDialog):
    """Dialog to create a Contour Flange from an open polyline of points."""

    def __init__(self, parent=None, sketches=None):
        super().__init__(parent)
        self.sketches = sketches or {}
        self.setWindowTitle("Contour Flange")
        self.resize(460, 480)
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.distance_spin = QDoubleSpinBox()
        unit = get_display_unit()
        self.distance_spin.setRange(0.004, 400.0 if unit == "in" else 10000.0)
        self.distance_spin.setValue(to_display(10.0, unit))
        self.distance_spin.setSuffix(unit_suffix(unit))
        self.distance_spin.setDecimals(3 if unit == "in" else 2)
        form.addRow("Distance:", self.distance_spin)

        self.angle_spin = QDoubleSpinBox()
        self.angle_spin.setRange(-180.0, 180.0)
        self.angle_spin.setValue(90.0)
        self.angle_spin.setSuffix(" °")
        form.addRow("Angle:", self.angle_spin)

        self.break_edge_spin = QDoubleSpinBox()
        self.break_edge_spin.setRange(-1, 100)
        self.break_edge_spin.setValue(-1)
        self.break_edge_spin.setDecimals(0)
        self.break_edge_spin.setToolTip(
            "Optional 0-based edge index on the face to break/open at when loading from a closed face loop. "
            "-1 = use original vertex order. "
            "If an edge belonging to the selected face is already selected in the viewport, "
            "it will be mapped and this value set automatically."
        )
        form.addRow("Break edge (face load):", self.break_edge_spin)

        self.sketch_combo = QComboBox()
        self.sketch_combo.addItem("(none)", None)
        for sid, sk in self.sketches.items():
            self.sketch_combo.addItem(f"{sk.name} ({sid[:8]})", sid)
        form.addRow("Sketch:", self.sketch_combo)
        layout.addLayout(form)

        layout.addWidget(QLabel("Polyline points (one per line: x y z):"))
        self.points_edit = QTextEdit()
        self.points_edit.setPlainText("0 0 0\n20 0 0\n20 15 0\n10 15 0")
        layout.addWidget(self.points_edit)

        btn_row = QHBoxLayout()
        load_sketch_btn = QPushButton("Load from selected Sketch")
        load_sketch_btn.clicked.connect(self._load_from_sketch)
        btn_row.addWidget(load_sketch_btn)

        load_edges_btn = QPushButton("Load from selected Edges")
        load_edges_btn.clicked.connect(self._load_from_edges)
        btn_row.addWidget(load_edges_btn)

        load_face_btn = QPushButton("Load from selected Face")
        load_face_btn.clicked.connect(self._load_from_face)
        btn_row.addWidget(load_face_btn)
        layout.addLayout(btn_row)

        btns = QHBoxLayout()
        ok = QPushButton("Create")
        ok.clicked.connect(self.accept)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(ok)
        btns.addWidget(cancel)
        layout.addLayout(btns)

    def _load_from_sketch(self) -> None:
        """Populate points from the chosen sketch if it has an open polyline."""
        sid = self.sketch_combo.currentData()
        if not sid or sid not in self.sketches:
            QMessageBox.information(self, "No Sketch", "Select a sketch first.")
            return
        sketch = self.sketches[sid]
        pts = extract_open_polyline(sketch)
        if len(pts) < 2:
            QMessageBox.warning(self, "No Open Profile", "Selected sketch has no extractable open polyline of lines.")
            return
        lines = [" ".join(f"{c:.4g}" for c in p) for p in pts]
        self.points_edit.setPlainText("\n".join(lines))

    def _load_from_edges(self) -> None:
        """Populate points from currently selected mesh edges in the viewport."""
        parent = self.parent()
        if not parent or not hasattr(parent, "viewport"):
            QMessageBox.information(self, "No Viewport", "Cannot access viewport selection.")
            return
        vp = parent.viewport
        if not vp.selected_edge_indices:
            QMessageBox.information(self, "No Edges", "Select one or more edges in the viewport first (Edge mode).")
            return
        data = vp._active_mesh_world()
        if data is None:
            QMessageBox.warning(self, "No Mesh", "No mesh available for edge extraction.")
            return
        verts, faces, obj = data
        mesh = obj.mesh
        pts = extract_polyline_from_mesh_edges(mesh, list(vp.selected_edge_indices))
        if len(pts) < 2:
            QMessageBox.warning(self, "No Chain", "Selected edges do not form a simple open chain.")
            return
        lines = [" ".join(f"{c:.4g}" for c in p) for p in pts]
        self.points_edit.setPlainText("\n".join(lines))

    def _load_from_face(self) -> None:
        """Populate points from the boundary loop of the first selected face."""
        parent = self.parent()
        if not parent or not hasattr(parent, "viewport"):
            QMessageBox.information(self, "No Viewport", "Cannot access viewport selection.")
            return
        vp = parent.viewport
        if not vp.selected_face_indices:
            QMessageBox.information(
                self,
                "No Face",
                "Select a face in the viewport first (Face selection mode).",
            )
            return
        data = vp._active_mesh_world()
        if data is None:
            QMessageBox.warning(self, "No Mesh", "No mesh available for face extraction.")
            return
        _, _, obj = data
        mesh = obj.mesh
        face_idx = next(iter(vp.selected_face_indices))
        # Auto-map a selected viewport edge to the face-edge index when possible
        auto_break = None
        if vp.selected_edge_indices:
            for ei in sorted(vp.selected_edge_indices):
                mapped = find_face_edge_index(mesh, face_idx, ei)
                if mapped is not None:
                    auto_break = mapped
                    break
        if auto_break is not None:
            self.break_edge_spin.setValue(auto_break)
        break_at = int(self.break_edge_spin.value())
        break_edge = break_at if break_at >= 0 else None
        pts = extract_face_loop_polyline(mesh, face_idx, open_path=True, break_edge=break_edge)
        if len(pts) < 2:
            QMessageBox.warning(self, "No Loop", "Selected face has no usable boundary loop.")
            return
        lines = [" ".join(f"{c:.4g}" for c in p) for p in pts]
        self.points_edit.setPlainText("\n".join(lines))

    def get_values(self) -> dict:
        points = parse_polyline_points(self.points_edit.toPlainText())
        return {
            "distance": from_display(self.distance_spin.value()),
            "angle_deg": self.angle_spin.value(),
            "points": points,
        }


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)
        self.viewport = ViewportWidget()
        self.setCentralWidget(self.viewport)

        # Scene for viewport objects (meshes, previews, etc.)
        self.scene = Scene(name="Main")
        self.viewport.set_scene(self.scene)

        self.parts: list[Part] = [Part(name="Part 1")]
        self.current_part: Part = self.parts[0]

        self.feature_tree = FeatureTreeWidget()
        self.feature_tree.set_history(self.current_part.feature_history)
        self.feature_tree.open_sketch_requested.connect(self._on_open_sketch_requested)
        dock = QDockWidget("Feature Tree", self)
        dock.setWidget(self.feature_tree)
        self.addDockWidget(1, dock)

        self.property_panel = PropertyPanel()
        self.property_panel.set_context(
            self.current_part.feature_history,
            getattr(self.current_part, "parameters", None),
        )
        self.feature_tree.feature_selected.connect(self.property_panel.show_feature)
        self.property_panel.properties_changed.connect(self._on_properties_changed)
        prop_dock = QDockWidget("Properties", self)
        prop_dock.setWidget(self.property_panel)
        self.addDockWidget(2, prop_dock)

        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction("Export STEP\u2026", self.export_step)
        file_menu.addAction("E&xit", self.close)

        sketch_menu = menubar.addMenu("&Sketch")
        sketch_menu.addAction("Create Sketch on XY Plane", self.create_sketch_xy)
        sketch_menu.addAction("Create Sketch on Selected Face", self.create_sketch_on_selected_face)

        create_menu = menubar.addMenu("&Create")
        create_menu.addAction("Contour Flange\u2026", self.create_contour_flange)

        mfg = menubar.addMenu("&Manufacturing")
        mfg.addAction("Toolpath Preview\u2026", self.show_toolpath_preview)
        mfg.addAction("Multi-Setup Program\u2026", self.show_multi_setup)
        mfg.addAction("Rough + Finish Pair\u2026", self.show_rough_finish)
        mfg.addAction("Branched Flat Pattern\u2026", self.show_branched_flat_pattern)
        mfg.addAction("Contour Flange Flat Pattern\u2026", self.show_contour_flange_flat_pattern)
        mfg.addAction("Add Sample Flat Preview to Viewport", self.add_sample_flat_preview)
        mfg.addAction("Add Shaped Flat Preview to Viewport", self.add_shaped_flat_preview)
        mfg.addAction("Add Multi-Body Shaped Flat Previews to Viewport", self.add_multi_body_shaped_flat_previews)
        mfg.addAction("Show Residual Overlay…", self.show_residual_overlay)
        mfg.addAction("Joinery Rules\u2026", self.show_joinery_rules)
        mfg.addAction("Export Shop Drawing\u2026", self.export_shop_drawing)

        help_menu = menubar.addMenu("&Help")
        help_menu.addAction("Geometry Kernel Status\u2026", self.show_geometry_kernel_status)
        help_menu.addAction("Sheet Metal B-Rep Status\u2026", self.show_sheet_metal_brep_status)
        help_menu.addAction("Toggle Display Units (mm / in)", self.toggle_display_units)

        # Status bar with display unit
        self._refresh_status_bar()

    def _refresh_status_bar(self) -> None:
        unit = get_display_unit()
        self.statusBar().showMessage(f"Display units: {unit} (base: mm)")

    def toggle_display_units(self) -> None:
        """Switch between mm and in display units and refresh the status bar."""
        current = get_display_unit()
        new_unit = "in" if current == "mm" else "mm"
        set_display_unit(new_unit)
        self._refresh_status_bar()
        QMessageBox.information(
            self,
            "Display Units",
            f"Display units switched to {new_unit}.\n"
            "Base unit remains millimeters. Existing dialogs opened after this change will use the new unit.",
        )

    def create_contour_flange(self) -> None:
        """Open dialog to create a Contour Flange from user-specified polyline points."""
        dlg = ContourFlangeDialog(self, sketches=self.current_part.sketches)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        vals = dlg.get_values()
        points = vals.get("points") or []
        if len(points) < 2:
            QMessageBox.warning(self, "Contour Flange", "Need at least 2 valid points (x y z per line).")
            return
        try:
            feat = ContourFlangeFeature(
                points=points,
                distance=vals["distance"],
                angle_deg=vals["angle_deg"],
                name="Contour Flange",
            )
            self.current_part.feature_history.add_contour_flange(feat)
            self.feature_tree.refresh()
            QMessageBox.information(
                self,
                "Contour Flange",
                f"Added Contour Flange with {len(points)} points, distance {vals['distance']}.",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Contour Flange Error", str(exc))

    def show_toolpath_preview(self) -> None:
        job = ToolpathJob(
            operation="pocket",
            width=50,
            height=30,
            depth=5,
            tool_diameter=6,
            strategy="concentric",
            name="Sample Pocket",
        )
        show_toolpath_preview(job, parent=self, viewport=self.viewport)

    def show_residual_overlay(self) -> None:
        """Compute residual corner mesh for a sample rest-machining pocket and add it to the viewport.

        Uses pure-Python prism approximation (always available). Also sets viewport stock overlays
        for the four residual regions so they are visible even without a full mesh render path.
        Schema-validates the resulting Mesh.
        """
        try:
            # Sample rest-machining parameters (larger previous tool leaves corner residuals)
            width, height, depth = 50.0, 30.0, 5.0
            prev_dia, curr_dia = 10.0, 6.0
            res = compute_residual_mesh(
                width=width,
                height=height,
                depth=depth,
                previous_tool_diameter=prev_dia,
                current_tool_diameter=curr_dia,
            )
            mesh = res.get("mesh")
            if mesh is None:
                QMessageBox.information(
                    self,
                    "Residual Overlay",
                    res.get("notes", "No residual to display."),
                )
                return

            base_name = "ResidualOverlay"
            name = base_name
            i = 1
            while self.scene.get_object(name) is not None:
                name = f"{base_name}_{i}"
                i += 1
            obj = SceneObject(name=name, mesh=mesh)
            self.scene.add_object(obj)
            self.scene.select(obj, clear=True)
            self.scene.validate()

            # Also expose the four corner boxes as stock overlays for immediate visual feedback
            if hasattr(self.viewport, "set_stock_overlays"):
                boxes = []
                side = res.get("residual_area", 0) ** 0.5 / 2.0  # rough; better from regions
                # Use centers from a quick recompute of regions
                from pymodeler.core.toolpath import compute_rest_residuals
                residuals = compute_rest_residuals(width, height, prev_dia, curr_dia)
                for region in residuals.get("regions", []):
                    cx, cy = region["center"]
                    half = region["side"] / 2.0
                    # stock box: (ox, oy, zt, w, h, d)
                    boxes.append((cx - half, cy - half, 0.0, region["side"], region["side"], depth))
                if boxes:
                    self.viewport.set_stock_overlays(boxes)

            # Semi-transparent residual mesh overlay (red, ~35% opacity) for Boolean residual polish
            if hasattr(self.viewport, "set_residual_overlay"):
                self.viewport.set_residual_overlay(
                    mesh,
                    color=(1.0, 0.2, 0.2),
                    alpha=0.35,
                    name=name,
                )
            # Also assign the same material to the SceneObject so the full mesh draw path
            # consumes it (object_materials lookup) in addition to the residual overlay batch.
            if hasattr(self.viewport, "set_object_material"):
                self.viewport.set_object_material(
                    name,
                    color=(1.0, 0.2, 0.2),
                    alpha=0.35,
                    name="Residual",
                )

            notes = res.get("notes", "")
            vol = res.get("volume_estimate", 0.0)
            QMessageBox.information(
                self,
                "Residual Overlay Added",
                f"Added residual corner mesh '{name}' to the viewport.\n"
                f"{notes}\n"
                f"Estimated residual volume: {vol:.2f}\n"
                f"Vertices: {len(mesh.vertices)}  Faces: {len(mesh.faces)}\n"
                f"Semi-transparent residual overlay (α=0.35) + stock corner overlays updated.",
            )
            if hasattr(self.viewport, "update"):
                self.viewport.update()
        except Exception as exc:
            QMessageBox.critical(self, "Residual Overlay Error", str(exc))

    def show_multi_setup(self) -> None:
        dlg = MultiSetupDialog(self)
        dlg.exec()

    def show_rough_finish(self) -> None:
        rough, finish = create_rough_finish_pair(60, 40, 8, name_prefix="Sample")
        prog = MultiSetupProgram(
            [(rough, 1, "Roughing"), (finish, 1, "Finishing")],
            name="Rough+Finish Demo",
        )
        prog.generate()
        QMessageBox.information(
            self,
            "Rough + Finish",
            f"Generated program with tool change.\nEstimated length: {prog.estimated_length:.1f}\n\nFirst lines:\n"
            + "\n".join(prog.gcode.splitlines()[:12]),
        )

    def show_branched_flat_pattern(self) -> None:
        dlg = BranchedFlatPatternDialog(self)
        dlg.exec()

    def show_contour_flange_flat_pattern(self) -> None:
        """Open the contour-flange flat-pattern preview.

        Prefers the most recent ContourFlangeFeature in the current part;
        otherwise the dialog loads a sample L-contour.
        """
        feat = None
        hist = getattr(self.current_part, "feature_history", None)
        if hist and hasattr(hist, "features"):
            for f in reversed(hist.features):
                if getattr(f, "type", None) == "contour_flange":
                    feat = f
                    break
        dlg = ContourFlangeFlatPatternDialog(self, feature=feat)
        dlg.exec()

    def add_sample_flat_preview(self) -> None:
        """Create a sample pure-Python flat-pattern preview mesh and add it to the viewport scene.

        Uses a simple L-bracket linear chain (50 mm + 90° + 40 mm, t=1.5 mm, width=30 mm).
        The mesh is always generated (no geometry kernel required). It is added as a SceneObject
        so the user can select/inspect it; schema validation is performed.
        """
        try:
            mesh = make_flat_preview_mesh(
                flange_lengths=[50.0, 40.0],
                bend_angles_deg=[90.0],
                thickness=1.5,
                bend_radius=1.5,
                k_factor=0.33,
                width=30.0,
                name="SampleFlatPreview",
            )
            # Ensure unique name if already present
            base_name = "SampleFlatPreview"
            name = base_name
            i = 1
            while self.scene.get_object(name) is not None:
                name = f"{base_name}_{i}"
                i += 1
            obj = SceneObject(name=name, mesh=mesh)
            self.scene.add_object(obj)
            self.scene.select(obj, clear=True)
            # Validate the scene (schema-driven)
            self.scene.validate()
            flat_len = mesh.metadata.get("flat_length", 0)
            QMessageBox.information(
                self,
                "Flat Preview Added",
                f"Added pure-Python flat-pattern preview '{name}' to the viewport.\n"
                f"Size: {flat_len:.2f} × 30.0 × 1.5 mm\n"
                f"Vertices: {len(mesh.vertices)}  Faces: {len(mesh.faces)}\n"
                f"Select it in the viewport to inspect.",
            )
            if hasattr(self.viewport, "update"):
                self.viewport.update()
        except Exception as exc:
            QMessageBox.critical(self, "Flat Preview Error", str(exc))

    def add_shaped_flat_preview(self) -> None:
        """Create a sample shaped pure-Python flat-pattern preview mesh (path-following) and add it to the viewport.

        Uses the same L-bracket linear chain as the rectangular sample. The mesh follows the true
        unfolded centerline with sampled bend arcs, giving a more accurate visual of the flat pattern.
        """
        try:
            mesh = make_shaped_flat_preview_mesh(
                flange_lengths=[50.0, 40.0],
                bend_angles_deg=[90.0],
                thickness=1.5,
                bend_radius=1.5,
                k_factor=0.33,
                width=30.0,
                name="SampleShapedFlatPreview",
            )
            base_name = "SampleShapedFlatPreview"
            name = base_name
            i = 1
            while self.scene.get_object(name) is not None:
                name = f"{base_name}_{i}"
                i += 1
            obj = SceneObject(name=name, mesh=mesh)
            self.scene.add_object(obj)
            self.scene.select(obj, clear=True)
            self.scene.validate()
            flat_len = mesh.metadata.get("flat_length", 0)
            pts = mesh.metadata.get("centerline_points", 0)
            QMessageBox.information(
                self,
                "Shaped Flat Preview Added",
                f"Added shaped pure-Python flat-pattern preview '{name}' to the viewport.\n"
                f"Flat length: {flat_len:.2f} mm  Width: 30.0 mm  Thickness: 1.5 mm\n"
                f"Centerline points: {pts}  Vertices: {len(mesh.vertices)}  Faces: {len(mesh.faces)}\n"
                f"Select it in the viewport to inspect the path-following shape.",
            )
            if hasattr(self.viewport, "update"):
                self.viewport.update()
        except Exception as exc:
            QMessageBox.critical(self, "Shaped Flat Preview Error", str(exc))

    def add_multi_body_shaped_flat_previews(self) -> None:
        """Create sample multi-body shaped pure-Python flat-preview meshes and add them to the viewport.

        Demonstrates two independent linear chains (L-bracket + simple channel) stacked in Y.
        Always available; no geometry kernel required.
        """
        try:
            bodies = [
                {"flange_lengths": [50.0, 40.0], "bend_angles_deg": [90.0]},
                {"flange_lengths": [30.0, 20.0, 30.0], "bend_angles_deg": [90.0, -90.0]},
            ]
            meshes = make_multi_body_shaped_flat_preview_meshes(
                bodies,
                thickness=1.5,
                bend_radius=1.5,
                k_factor=0.33,
                width=25.0,
                name_prefix="MultiBodyShaped",
            )
            added = []
            for mesh in meshes:
                base_name = mesh.name or "MultiBodyShaped"
                name = base_name
                i = 1
                while self.scene.get_object(name) is not None:
                    name = f"{base_name}_{i}"
                    i += 1
                obj = SceneObject(name=name, mesh=mesh)
                self.scene.add_object(obj)
                added.append(name)
            if added:
                self.scene.select(self.scene.get_object(added[0]), clear=True)
            self.scene.validate()
            QMessageBox.information(
                self,
                "Multi-Body Shaped Previews Added",
                f"Added {len(added)} multi-body shaped flat-preview meshes to the viewport.\n"
                + "\n".join(f"  • {n}" for n in added)
                + "\nSelect them in the viewport to inspect.",
            )
            if hasattr(self.viewport, "update"):
                self.viewport.update()
        except Exception as exc:
            QMessageBox.critical(self, "Multi-Body Shaped Preview Error", str(exc))

    def show_joinery_rules(self) -> None:
        """Open the joinery rules viewer / suggester."""
        dlg = JoineryRulesDialog(self)
        dlg.exec()

    def export_step(self) -> None:
        """Export the preferred mesh as a faceted STEP file.

        Preference: current Part body → viewport active mesh → sample cube.
        Confirmation reports source, vertex/face counts, and display-unit preference.
        """
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export STEP",
            "model.stp",
            "STEP Files (*.stp *.step);;All Files (*)",
        )
        if not path:
            return

        mesh = None
        source = "none"
        # Prefer current part body
        part = self.current_part
        if part and getattr(part, "body", None) is not None and getattr(part.body, "vertices", None):
            mesh = part.body
            source = f"Part '{part.name}' body"
        else:
            # Viewport active
            data = self.viewport._active_mesh_world()
            if data is not None:
                _, _, obj = data
                if obj and obj.mesh and getattr(obj.mesh, "vertices", None):
                    mesh = obj.mesh
                    source = f"Viewport object '{obj.name}'"
        if mesh is None:
            # Fallback sample
            mesh = create_cube(name="SampleCube")
            source = "sample cube"

        try:
            export_mesh_to_step(mesh, path)
            verts = len(mesh.vertices)
            faces = len(mesh.faces)
            unit = get_display_unit()
            QMessageBox.information(
                self,
                "STEP Exported",
                f"Exported {source} mesh to {path}\n"
                f"Vertices: {verts}  Faces: {faces}\n"
                f"Display units: {unit} (base mm)",
            )
        except Exception as exc:
            QMessageBox.critical(self, "STEP Export Error", str(exc))

    def export_shop_drawing(self) -> None:
        """Export a basic shop drawing of the current part."""
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Shop Drawing",
            "shop_drawing.dxf",
            "DXF Files (*.dxf);;All Files (*)",
        )
        if not path:
            return
        try:
            export_part_shop_drawing(self.current_part, path)
            summary = shop_drawing_summary(self.current_part)
            QMessageBox.information(
                self,
                "Shop Drawing",
                f"Exported shop drawing to {path}\n\n{summary}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Shop Drawing Error", str(exc))

    def create_sketch_xy(self) -> None:
        """Create a new sketch on the XY plane and open the editor."""
        from pymodeler.core.sketch import Sketch
        sk = Sketch(name="Sketch on XY")
        self.current_part.add_sketch(sk)
        self.feature_tree.refresh()
        self._open_sketch_editor(sk)

    def create_sketch_on_selected_face(self) -> None:
        """Create a sketch on the currently selected face (if any)."""
        vp = self.viewport
        if not vp.selected_face_indices:
            QMessageBox.information(self, "No Face", "Select a face first.")
            return
        data = vp._active_mesh_world()
        if data is None:
            QMessageBox.warning(self, "No Mesh", "No mesh for face selection.")
            return
        _, _, obj = data
        mesh = obj.mesh
        face_idx = next(iter(vp.selected_face_indices))
        try:
            plane = plane_from_face(mesh, face_idx)
            sk = create_sketch_on_plane(plane, name=f"Sketch on Face {face_idx}")
            self.current_part.add_sketch(sk)
            self.feature_tree.refresh()
            self._open_sketch_editor(sk)
        except Exception as exc:
            QMessageBox.critical(self, "Sketch on Face", str(exc))

    def _open_sketch_editor(self, sketch: Sketch) -> None:
        """Open the sketch editor dock or dialog."""
        # Simple: show a message for now; full editor integration can be expanded later
        QMessageBox.information(
            self,
            "Sketch Created",
            f"Sketch '{sketch.name}' created and added to the part.\n"
            "Full interactive editor is available via the feature tree.",
        )

    def _on_open_sketch_requested(self, sketch_id: str) -> None:
        """Handle request from feature tree to open a sketch."""
        sk = self.current_part.sketches.get(sketch_id)
        if sk:
            self._open_sketch_editor(sk)

    def _on_properties_changed(self) -> None:
        """Refresh after property edits."""
        self.feature_tree.refresh()

    def show_geometry_kernel_status(self) -> None:
        """Show geometry kernel availability status."""
        from pymodeler.core.boolean import get_geometry_kernel_status
        status = get_geometry_kernel_status()
        lines = [f"{k}: {v}" for k, v in status.items()]
        QMessageBox.information(self, "Geometry Kernel Status", "\n".join(lines))

    def show_sheet_metal_brep_status(self) -> None:
        """Show sheet-metal B-Rep / CadQuery status."""
        status = get_brep_status()
        lines = [f"CadQuery available: {status['cadquery_available']}", "", "Capabilities:"]
        lines.extend(f"  • {c}" for c in status["capabilities"])
        QMessageBox.information(self, "Sheet Metal B-Rep Status", "\n".join(lines))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
