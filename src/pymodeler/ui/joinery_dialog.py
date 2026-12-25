"""Joinery Rules dialog: view, filter, persist, and generate holes from selected edges.

Supports multi-body generation: holes are placed into the Part belonging to each
SceneObject, with centers transformed from world space back to the object's local space.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
    QComboBox,
    QDoubleSpinBox,
    QLabel,
    QFileDialog,
    QMessageBox,
    QHeaderView,
    QAbstractItemView,
)

from pymodeler.core.joinery import (
    JoineryRules,
    create_default_joinery_rules,
    place_holes_into_parts,
    estimate_thickness_from_mesh,
    estimate_thickness_from_faces,
    infer_joinery_context,
    compute_fastener_positions,
)
from pymodeler.core.display_units import get_display_unit, to_display, from_display, unit_suffix
from pymodeler.core.features_core_b import HoleFeature



class JoineryRulesDialog(QDialog):
    """Dialog for managing joinery rules and generating hole features from edges."""

    def __init__(self, parent: Optional[Any] = None, rules: Optional[JoineryRules] = None):
        super().__init__(parent)
        self.setWindowTitle("Joinery Rules")
        self.resize(900, 600)
        self.rules = rules or create_default_joinery_rules()
        self._parent = parent
        self._last_edge_length: Optional[float] = None

        layout = QVBoxLayout(self)

        # Filter row
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Material:"))
        self.material_combo = QComboBox()
        self.material_combo.addItems(["(any)", "wood", "metal", "plastic", "composite", "other"])
        filter_row.addWidget(self.material_combo)

        filter_row.addWidget(QLabel("Thickness:"))
        self.thickness_spin = QDoubleSpinBox()
        unit = get_display_unit()
        max_display = to_display(200.0, unit)
        self.thickness_spin.setRange(0.0, max(max_display, 1.0))
        self.thickness_spin.setValue(to_display(18.0, unit))
        self.thickness_spin.setSuffix(unit_suffix(unit))
        self.thickness_spin.setDecimals(3 if unit == "in" else 2)
        filter_row.addWidget(self.thickness_spin)

        filter_row.addWidget(QLabel("Joint:"))
        self.joint_combo = QComboBox()
        self.joint_combo.addItems(
            ["(any)", "dowel", "dado", "rabbet", "confirmat", "cam_lock", "pocket_screw", "biscuit", "screw"]
        )
        filter_row.addWidget(self.joint_combo)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_suggestions)
        filter_row.addWidget(refresh_btn)

        auto_btn = QPushButton("Auto from selection")
        auto_btn.setToolTip("Estimate thickness and material category from selected faces, edges, part, or viewport mesh")
        auto_btn.clicked.connect(self._auto_from_selection)
        filter_row.addWidget(auto_btn)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        # Table
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["Name", "Type", "Min T", "Max T", "Fastener Ø", "Strength", "# Fit", "Score"]
        )
        # Header tooltips explaining the ranking columns
        header = self.table.horizontalHeader()
        fit_header = self.table.horizontalHeaderItem(6)
        if fit_header is not None:
            fit_header.setToolTip(
                "Number of fasteners that fit along the remembered edge length "
                "(using the rule's spacing + edge_distance). Shows '—' when no edge length is known."
            )
        score_header = self.table.horizontalHeaderItem(7)
        if score_header is not None:
            score_header.setToolTip(
                "Suitability ranking score used by the suggest engine: "
                "(number of fasteners that fit × 100) + strength_rating. "
                "Higher is better. Shows strength only when no edge length is known. "
                "0 if the rule cannot place any fastener."
            )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        # Action buttons
        btn_row = QHBoxLayout()
        gen_btn = QPushButton("Generate from Edge…")
        gen_btn.clicked.connect(self._generate_from_edges)
        btn_row.addWidget(gen_btn)

        save_btn = QPushButton("Save…")
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(save_btn)

        load_btn = QPushButton("Load…")
        load_btn.clicked.connect(self._load)
        btn_row.addWidget(load_btn)

        import_btn = QPushButton("Import…")
        import_btn.clicked.connect(self._import_rules)
        btn_row.addWidget(import_btn)

        paste_btn = QPushButton("Paste Import")
        paste_btn.clicked.connect(self._paste_import)
        btn_row.addWidget(paste_btn)

        export_btn = QPushButton("Export…")
        export_btn.clicked.connect(self._export_rules)
        btn_row.addWidget(export_btn)

        btn_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        self._refresh_suggestions()

    def _refresh_suggestions(self) -> None:
        """Populate table with rules matching current filters."""
        mat = self.material_combo.currentText()
        material = None if mat == "(any)" else mat
        raw = self.thickness_spin.value()
        thick = from_display(raw) if raw > 0 else None
        jt = self.joint_combo.currentText()
        joint = None if jt == "(any)" else jt

        suggestions = self.rules.suggest(
            material_category=material,
            thickness=thick,
            joint_type=joint,
            edge_length=self._last_edge_length,
            limit=50,
        )
        self.table.setRowCount(0)
        for r in suggestions:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(r.get("name", "")))
            self.table.setItem(row, 1, QTableWidgetItem(r.get("joint_type", "")))
            self.table.setItem(row, 2, QTableWidgetItem(str(r.get("min_thickness", ""))))
            self.table.setItem(row, 3, QTableWidgetItem(str(r.get("max_thickness", ""))))
            self.table.setItem(row, 4, QTableWidgetItem(str(r.get("fastener_diameter", ""))))
            self.table.setItem(row, 5, QTableWidgetItem(str(r.get("strength_rating", ""))))
            # Fastener count that fits the remembered edge length (or em-dash if unknown)
            n_fit = "—"
            n = 0
            if self._last_edge_length is not None and self._last_edge_length > 0:
                positions = compute_fastener_positions(
                    self._last_edge_length,
                    r.get("spacing"),
                    r.get("edge_distance"),
                )
                n = len(positions)
                n_fit = str(n)
            fit_item = QTableWidgetItem(n_fit)
            if self._last_edge_length is not None and self._last_edge_length > 0:
                spacing = r.get("spacing")
                edge_dist = r.get("edge_distance")
                fit_item.setToolTip(
                    f"{n} fastener(s) fit on a {self._last_edge_length:.1f} mm edge "
                    f"(spacing={spacing}, edge_distance={edge_dist})"
                )
            else:
                fit_item.setToolTip("No edge length remembered — use Auto from selection to enable ranking by fit count")
            self.table.setItem(row, 6, fit_item)

            # Suitability score (same ranking used by JoineryRules.suggest)
            strength = float(r.get("strength_rating", 0))
            score = strength
            score_tip = f"Strength rating only: {strength:.0f} (no edge length)"
            if self._last_edge_length is not None and self._last_edge_length > 0:
                spacing = r.get("spacing")
                if spacing is not None and spacing > 0 and n == 0:
                    score = 0.0
                    score_tip = "Cannot place any fastener on this edge length (score = 0)"
                else:
                    score = n * 100.0 + strength
                    score_tip = (
                        f"Score = {n} fastener(s) × 100 + strength {strength:.0f} = {score:.0f}"
                    )
            score_item = QTableWidgetItem(f"{score:.0f}")
            score_item.setToolTip(score_tip)
            self.table.setItem(row, 7, score_item)

    def _auto_from_selection(self) -> None:
        """Estimate thickness and material category from the current selection.

        Uses infer_joinery_context which prefers selected faces for thickness,
        falls back to body AABB, extracts material from Part / SceneObject metadata
        (or MaterialStore lookup), and reports selected edge length when edges are selected.
        """
        parent = self._parent
        if not parent:
            QMessageBox.information(self, "No Context", "No parent window available.")
            return

        mesh = None
        face_indices = None
        edge_indices = None
        part = None
        scene_object = None
        material_store = getattr(parent, "material_store", None)

        # Prefer current part body
        if hasattr(parent, "current_part") and parent.current_part is not None:
            part = parent.current_part
            try:
                mesh = getattr(part, "body", None)
            except Exception:
                mesh = None

        # Fallback to viewport active mesh
        if (mesh is None or not getattr(mesh, "vertices", None)) and hasattr(parent, "viewport"):
            vp = parent.viewport
            if hasattr(vp, "_active_mesh_world"):
                data = vp._active_mesh_world()
                if data is not None:
                    try:
                        _, _, obj = data
                        mesh = getattr(obj, "mesh", None)
                        scene_object = obj
                    except Exception:
                        pass

        # Collect selection
        if hasattr(parent, "viewport"):
            vp = parent.viewport
            if getattr(vp, "selection_mode", None) == "face" and getattr(vp, "selected_face_indices", None):
                face_indices = list(vp.selected_face_indices)
            if getattr(vp, "selected_edges", None):
                # Flatten edge pairs from all objects for length estimate
                edge_indices = []
                for pairs in vp.selected_edges.values():
                    if pairs:
                        edge_indices.extend(pairs)

        ctx = infer_joinery_context(
            mesh=mesh,
            face_indices=face_indices,
            edge_indices=edge_indices,
            part=part,
            scene_object=scene_object,
            material_store=material_store,
        )
        thickness_mm = ctx["thickness"]
        material_cat = ctx["material_category"]
        edge_len = ctx["edge_length"]
        source = ctx["source"]

        if thickness_mm <= 0:
            QMessageBox.information(
                self,
                "No Body",
                "No mesh available to estimate thickness from (need a part body or viewport mesh).",
            )
            return

        unit = get_display_unit()
        self.thickness_spin.setValue(to_display(thickness_mm, unit))
        if material_cat and material_cat in ("wood", "metal", "plastic", "composite", "other"):
            idx = self.material_combo.findText(material_cat)
            if idx >= 0:
                self.material_combo.setCurrentIndex(idx)
        # Remember edge length for ranking by spacing suitability
        self._last_edge_length = edge_len if edge_len > 0 else None
        self._refresh_suggestions()

        msg = (
            f"Estimated thickness {to_display(thickness_mm, unit):.3g}{unit_suffix(unit)} "
            f"from {source}."
        )
        if material_cat:
            msg += f" Material category: {material_cat}."
        if edge_len > 0:
            msg += f" Selected edge length: {to_display(edge_len, unit):.3g}{unit_suffix(unit)}."
        QMessageBox.information(self, "Auto Suggest", msg)

    def _save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save Joinery Rules", "", "JSON (*.json)")
        if path:
            try:
                self.rules.save_to_file(path)
                QMessageBox.information(self, "Saved", f"Rules saved to {path}")
            except Exception as exc:
                QMessageBox.critical(self, "Save Error", str(exc))

    def _load(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Load Joinery Rules", "", "JSON (*.json)")
        if path:
            try:
                self.rules = JoineryRules.load_from_file(path)
                self._refresh_suggestions()
                QMessageBox.information(self, "Loaded", f"Rules loaded from {path}")
            except Exception as exc:
                QMessageBox.critical(self, "Load Error", str(exc))

    def _import_rules(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Rules", "", "JSON (*.json)")
        if not path:
            return
        try:
            import json
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            rules = data.get("rules", data) if isinstance(data, dict) else data
            if isinstance(rules, list):
                self._do_bulk_import(rules)
        except Exception as exc:
            QMessageBox.critical(self, "Import Error", str(exc))

    def _paste_import(self) -> None:
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        text = clipboard.text() if clipboard else ""
        if not text.strip():
            QMessageBox.information(self, "Paste", "Clipboard is empty.")
            return
        try:
            import json
            data = json.loads(text)
            rules = data.get("rules", data) if isinstance(data, dict) else data
            if isinstance(rules, list):
                self._do_bulk_import(rules)
        except Exception as exc:
            QMessageBox.critical(self, "Paste Error", str(exc))

    def _do_bulk_import(self, rules: list) -> None:
        """Bulk import helper (used by tests and import actions)."""
        if not rules:
            return
        # Ask about overwrite for duplicates
        reply = QMessageBox.question(
            self,
            "Import Rules",
            "Overwrite existing rules with the same name?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        overwrite = reply == QMessageBox.StandardButton.Yes
        summary = self.rules.import_rules(rules, overwrite=overwrite, skip_invalid=True)
        self._refresh_suggestions()
        QMessageBox.information(
            self,
            "Import Complete",
            f"Added: {summary['added']}  Updated: {summary['updated']}  Skipped: {summary['skipped']}",
        )

    def _export_rules(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Rules", "", "JSON (*.json)")
        if path:
            try:
                import json
                data = {"rules": self.rules.export_rules_list()}
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                QMessageBox.information(self, "Exported", f"Rules exported to {path}")
            except Exception as exc:
                QMessageBox.critical(self, "Export Error", str(exc))

    def _generate_from_edges(self) -> None:
        """Generate HoleFeatures from currently selected edges across multiple bodies.

        Places each hole into the Part belonging to its SceneObject, transforming
        the world-space center back to local coordinates.
        """
        parent = self._parent
        if not parent or not hasattr(parent, "viewport"):
            QMessageBox.information(self, "No Viewport", "Cannot access viewport selection.")
            return
        vp = parent.viewport
        if not vp.selected_edges:
            QMessageBox.information(self, "No Edges", "Select one or more edges in Edge mode first.")
            return

        # Determine selected rule (first table row or default)
        rule = None
        if self.table.rowCount() > 0:
            name = self.table.item(0, 0).text() if self.table.item(0, 0) else None
            if name:
                rule = self.rules.get_rule_by_name(name)
        if rule is None and self.rules.rules:
            rule = self.rules.rules[0]

        if not rule:
            QMessageBox.warning(self, "No Rule", "No joinery rule available.")
            return

        generated = 0
        for obj_name, edge_indices in list(vp.selected_edges.items()):
            if not edge_indices:
                continue
            # Find the SceneObject
            scene = getattr(vp, "_scene", None)
            if scene is None:
                continue
            obj = scene.get_object(obj_name)
            if obj is None or not getattr(obj, "mesh", None):
                continue

            # Extract world-space polyline from selected edges
            from pymodeler.core.sketch import extract_polyline_from_mesh_edges
            mesh = obj.mesh
            # Get world verts for extraction? extract works on mesh (local); we'll transform after
            pts_local = extract_polyline_from_mesh_edges(mesh, list(edge_indices))
            if len(pts_local) < 2:
                continue

            # Transform to world
            import numpy as np
            world_pts = obj.transform.transform_points(np.asarray(pts_local, dtype=float))
            world_pts_list = world_pts.tolist()

            # Generate holes in world space
            holes = self.rules.generate_hole_features(
                polyline=world_pts_list,
                closed=False,
                rule=rule,
            )

            # Find the Part for this object
            part = None
            if hasattr(obj, "metadata") and obj.metadata:
                part = obj.metadata.get("part")
            if part is None and hasattr(parent, "current_part"):
                part = parent.current_part  # fallback

            if part is None:
                continue

            # Transform centers back to local and add to the correct Part
            place_holes_into_parts(holes, obj, part)
            generated += len(holes)


        if generated:
            QMessageBox.information(
                self,
                "Holes Generated",
                f"Added {generated} hole feature(s) to the appropriate Part(s).",
            )
            # Refresh feature tree if available
            if hasattr(parent, "feature_tree") and hasattr(parent.feature_tree, "refresh"):
                parent.feature_tree.refresh()
        else:
            QMessageBox.information(self, "No Holes", "No holes could be generated from the selection.")
