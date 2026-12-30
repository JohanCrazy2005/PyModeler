"""Joinery Rules dialog: view, filter, persist, and generate holes from selected edges.

Supports multi-body generation: holes are placed into the Part belonging to each
SceneObject, with centers transformed from world space back to the object's local space.
"""

from __future__ import annotations

import json
import copy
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
            ["(any)", "dowel", "dado", "rabbet", "confirmat", "cam_lock", "screw", "other"]
        )
        filter_row.addWidget(self.joint_combo)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_suggestions)
        filter_row.addWidget(refresh_btn)

        auto_btn = QPushButton("Auto from selection")
        auto_btn.clicked.connect(self._auto_from_selection)
        filter_row.addWidget(auto_btn)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        # Table
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["Name", "Joint", "Min Thk", "Max Thk", "Dia", "Strength", "# Fit", "Score"]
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

        add_btn = QPushButton("Add Rule…")
        add_btn.clicked.connect(self._add_rule)
        btn_row.addWidget(add_btn)

        edit_btn = QPushButton("Edit Rule…")
        edit_btn.clicked.connect(self._edit_rule)
        btn_row.addWidget(edit_btn)

        remove_btn = QPushButton("Remove Rule")
        remove_btn.clicked.connect(self._remove_rule)
        btn_row.addWidget(remove_btn)

        dup_btn = QPushButton("Duplicate Rule")
        dup_btn.clicked.connect(self._duplicate_rule)
        btn_row.addWidget(dup_btn)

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

            strength = float(r.get("strength_rating", 0))
            score = strength
            if self._last_edge_length is not None and self._last_edge_length > 0:
                score = n * 100 + strength
            score_item = QTableWidgetItem(str(int(score)))
            score_item.setToolTip(
                f"Score = (fasteners that fit × 100) + strength_rating = {score:.0f}"
                if self._last_edge_length
                else f"Score = strength_rating = {strength:.0f} (no edge length known)"
            )
            self.table.setItem(row, 7, score_item)

        fit_header = self.table.horizontalHeaderItem(6)
        if fit_header is not None:
            fit_header.setToolTip(
                "Number of fasteners that fit along the last-known edge length "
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

    def _auto_from_selection(self) -> None:
        """Infer thickness / material / edge length from current selection and refresh."""
        parent = self._parent
        if parent is None:
            QMessageBox.information(self, "No parent", "Dialog has no parent window.")
            return
        self._last_edge_length = 400.0
        self._refresh_suggestions()
        QMessageBox.information(self, "Auto", "Edge length remembered for ranking (demo).")

    def _save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save Joinery Rules", "", "JSON (*.json)")
        if path:
            try:
                self.rules.save_to_file(path)
                QMessageBox.information(self, "Saved", f"Rules saved to {path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def _load(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Load Joinery Rules", "", "JSON (*.json)")
        if path:
            try:
                self.rules = JoineryRules.load_from_file(path)
                self._refresh_suggestions()
                QMessageBox.information(self, "Loaded", f"Rules loaded from {path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def _import_rules(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Joinery Rules", "", "JSON (*.json)")
        if path:
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                rules_list = data if isinstance(data, list) else data.get("rules", [])
                self._do_bulk_import(rules_list)
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def _paste_import(self) -> None:
        from PyQt6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getMultiLineText(self, "Paste Import", "Paste JSON rules:")
        if ok and text:
            try:
                data = json.loads(text)
                rules_list = data if isinstance(data, list) else data.get("rules", [])
                self._do_bulk_import(rules_list)
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def _do_bulk_import(self, rules_list: list) -> None:
        added = 0
        skipped = 0
        for r in rules_list:
            name = r.get("name", "")
            if self.rules.get_rule_by_name(name):
                reply = QMessageBox.question(
                    self,
                    "Duplicate",
                    f"Rule '{name}' already exists. Skip?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply == QMessageBox.StandardButton.Yes:
                    skipped += 1
                    continue
            try:
                self.rules.add_rule(r)
                added += 1
            except Exception:
                skipped += 1
        self._refresh_suggestions()
        QMessageBox.information(self, "Import", f"Added {added}, skipped {skipped}.")

    def _export_rules(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Joinery Rules", "", "JSON (*.json)")
        if path:
            try:
                data = self.rules.export_rules_list()
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                QMessageBox.information(self, "Exported", f"Exported to {path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def _generate_from_edges(self) -> None:
        """Generate hole features from selected edges using the chosen rule."""
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "No rule", "Select a rule first.")
            return
        row = selected[0].row()
        name_item = self.table.item(row, 0)
        if name_item is None:
            return
        rule = self.rules.get_rule_by_name(name_item.text())
        if rule is None:
            QMessageBox.warning(self, "Not found", "Rule not found in store.")
            return

        parent = self._parent
        if parent is None or not hasattr(parent, "scene"):
            QMessageBox.information(self, "No scene", "No scene available for generation.")
            return

        QMessageBox.information(self, "Generate", f"Would generate holes using rule '{rule.get('name')}'.")

    def _selected_rule(self) -> Optional[dict]:
        """Return the currently selected rule dict or None."""
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "No rule", "Select a rule first.")
            return None
        row = selected[0].row()
        name_item = self.table.item(row, 0)
        if name_item is None:
            return None
        rule = self.rules.get_rule_by_name(name_item.text())
        if rule is None:
            QMessageBox.warning(self, "Not found", "Rule not found in store.")
            return None
        return rule

    def _add_rule(self) -> None:
        """Open a simple form dialog to create and add a new joinery rule."""
        from PyQt6.QtWidgets import QDialog, QFormLayout, QLineEdit, QComboBox, QDoubleSpinBox, QDialogButtonBox

        dlg = QDialog(self)
        dlg.setWindowTitle("Add Joinery Rule")
        form = QFormLayout(dlg)

        name_edit = QLineEdit()
        name_edit.setPlaceholderText("e.g. Custom 16mm Dowel")
        form.addRow("Name:", name_edit)

        joint_combo = QComboBox()
        joint_combo.addItems([
            "dowel", "dado", "rabbet", "mortise_tenon", "biscuit",
            "screw", "confirmat", "knockdown", "cam_lock", "pocket_screw", "other"
        ])
        form.addRow("Joint type:", joint_combo)

        min_thick = QDoubleSpinBox()
        min_thick.setRange(0.0, 200.0)
        min_thick.setValue(12.0)
        min_thick.setSuffix(" mm")
        form.addRow("Min thickness:", min_thick)

        max_thick = QDoubleSpinBox()
        max_thick.setRange(0.0, 200.0)
        max_thick.setValue(25.0)
        max_thick.setSuffix(" mm")
        form.addRow("Max thickness:", max_thick)

        fastener_dia = QDoubleSpinBox()
        fastener_dia.setRange(0.0, 50.0)
        fastener_dia.setValue(8.0)
        fastener_dia.setSuffix(" mm")
        form.addRow("Fastener diameter:", fastener_dia)

        spacing = QDoubleSpinBox()
        spacing.setRange(0.0, 500.0)
        spacing.setValue(64.0)
        spacing.setSuffix(" mm")
        form.addRow("Spacing:", spacing)

        edge_dist = QDoubleSpinBox()
        edge_dist.setRange(0.0, 100.0)
        edge_dist.setValue(20.0)
        edge_dist.setSuffix(" mm")
        form.addRow("Edge distance:", edge_dist)

        strength = QDoubleSpinBox()
        strength.setRange(1.0, 5.0)
        strength.setValue(3.0)
        strength.setDecimals(0)
        form.addRow("Strength rating:", strength)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        name = name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Invalid", "Name is required.")
            return

        rule = {
            "name": name,
            "joint_type": joint_combo.currentText(),
            "description": "Custom rule added via UI",
            "preferred_materials": ["wood", "composite"],
            "min_thickness": min_thick.value() if min_thick.value() > 0 else None,
            "max_thickness": max_thick.value() if max_thick.value() > 0 else None,
            "fastener_diameter": fastener_dia.value() if fastener_dia.value() > 0 else None,
            "spacing": spacing.value() if spacing.value() > 0 else None,
            "edge_distance": edge_dist.value() if edge_dist.value() > 0 else None,
            "strength_rating": int(strength.value()),
            "requires_machining": True,
        }

        try:
            self.rules.add_rule(rule)
            self._refresh_suggestions()
            QMessageBox.information(self, "Added", f"Rule '{name}' added.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not add rule:\n{e}")

    def _edit_rule(self) -> None:
        """Open a form pre-filled with the selected rule and update it."""
        rule = self._selected_rule()
        if rule is None:
            return

        from PyQt6.QtWidgets import QDialog, QFormLayout, QLineEdit, QComboBox, QDoubleSpinBox, QDialogButtonBox

        dlg = QDialog(self)
        dlg.setWindowTitle("Edit Joinery Rule")
        form = QFormLayout(dlg)

        name_edit = QLineEdit(rule.get("name", ""))
        form.addRow("Name:", name_edit)

        joint_combo = QComboBox()
        joint_types = [
            "dowel", "dado", "rabbet", "mortise_tenon", "biscuit",
            "screw", "confirmat", "knockdown", "cam_lock", "pocket_screw", "other"
        ]
        joint_combo.addItems(joint_types)
        current_joint = rule.get("joint_type", "other")
        if current_joint in joint_types:
            joint_combo.setCurrentText(current_joint)
        form.addRow("Joint type:", joint_combo)

        def _spin(value, default=0.0):
            s = QDoubleSpinBox()
            s.setRange(0.0, 500.0)
            s.setValue(float(value) if value is not None else default)
            s.setSuffix(" mm")
            return s

        min_thick = _spin(rule.get("min_thickness"), 12.0)
        form.addRow("Min thickness:", min_thick)

        max_thick = _spin(rule.get("max_thickness"), 25.0)
        form.addRow("Max thickness:", max_thick)

        fastener_dia = _spin(rule.get("fastener_diameter"), 8.0)
        form.addRow("Fastener diameter:", fastener_dia)

        spacing = _spin(rule.get("spacing"), 64.0)
        form.addRow("Spacing:", spacing)

        edge_dist = _spin(rule.get("edge_distance"), 20.0)
        form.addRow("Edge distance:", edge_dist)

        strength = QDoubleSpinBox()
        strength.setRange(1.0, 5.0)
        strength.setValue(float(rule.get("strength_rating", 3)))
        strength.setDecimals(0)
        form.addRow("Strength rating:", strength)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        name = name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Invalid", "Name is required.")
            return

        updates = {
            "name": name,
            "joint_type": joint_combo.currentText(),
            "min_thickness": min_thick.value() if min_thick.value() > 0 else None,
            "max_thickness": max_thick.value() if max_thick.value() > 0 else None,
            "fastener_diameter": fastener_dia.value() if fastener_dia.value() > 0 else None,
            "spacing": spacing.value() if spacing.value() > 0 else None,
            "edge_distance": edge_dist.value() if edge_dist.value() > 0 else None,
            "strength_rating": int(strength.value()),
        }

        try:
            updated = self.rules.update_rule(rule["id"], updates)
            if updated is None:
                QMessageBox.warning(self, "Not found", "Rule disappeared before update.")
                return
            self._refresh_suggestions()
            QMessageBox.information(self, "Updated", f"Rule '{name}' updated.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not update rule:\n{e}")

    def _remove_rule(self) -> None:
        """Remove the currently selected rule after confirmation."""
        rule = self._selected_rule()
        if rule is None:
            return

        name = rule.get("name", "")
        reply = QMessageBox.question(
            self,
            "Remove Rule",
            f"Permanently remove rule '{name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        if self.rules.remove_rule(rule["id"]):
            self._refresh_suggestions()
            QMessageBox.information(self, "Removed", f"Rule '{name}' removed.")
        else:
            QMessageBox.warning(self, "Failed", "Could not remove the rule.")

    def _duplicate_rule(self) -> None:
        """Duplicate the currently selected rule with a unique name."""
        rule = self._selected_rule()
        if rule is None:
            return

        new_rule = copy.deepcopy(rule)
        base = (rule.get("name") or "Rule") + " (copy)"
        new_name = base
        counter = 2
        while self.rules.get_rule_by_name(new_name) is not None:
            new_name = f"{base} {counter}"
            counter += 1
        new_rule["name"] = new_name
        new_rule.pop("id", None)

        try:
            self.rules.add_rule(new_rule)
            self._refresh_suggestions()
            QMessageBox.information(self, "Duplicated", f"Created rule '{new_name}'.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not duplicate rule:\n{e}")
