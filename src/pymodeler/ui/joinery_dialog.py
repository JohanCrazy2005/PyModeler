"""Joinery Rules viewer and suggester dialog.

Displays the joinery rule library and lets the user filter
suggestions by material category and stock thickness.
Supports save / load of user-edited rule libraries as JSON,
plus simple add / remove / edit / reset / bulk import (file or paste).
"""

from __future__ import annotations

import json
from typing import Optional

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


from pymodeler.core.joinery import JoineryRules, create_default_joinery_rules
from pymodeler.core.display_units import get_display_unit, to_display, from_display, unit_suffix


class JoineryRulesDialog(QDialog):
    """Simple non-modal-capable dialog for browsing and suggesting joinery rules."""

    def __init__(self, parent: Optional[QWidget] = None, rules: Optional[JoineryRules] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Joinery Rules")
        self.resize(760, 560)
        self.rules = rules or create_default_joinery_rules()
        self._current_path: Optional[str] = None

        layout = QVBoxLayout(self)

        # Filter controls
        form = QFormLayout()
        self.material_combo = QComboBox()
        self.material_combo.addItems(["(any)", "wood", "composite", "metal", "plastic", "other"])
        form.addRow("Material category:", self.material_combo)

        unit = get_display_unit()
        self.thickness_spin = QDoubleSpinBox()
        self.thickness_spin.setRange(0.0, to_display(100.0, unit) * 2)
        self.thickness_spin.setValue(to_display(18.0, unit))
        self.thickness_spin.setSuffix(unit_suffix(unit))
        self.thickness_spin.setDecimals(3 if unit == "in" else 1)
        self.thickness_spin.setSpecialValueText("(any)")
        form.addRow("Stock thickness:", self.thickness_spin)

        self.joint_combo = QComboBox()
        self.joint_combo.addItems(
            ["(any)", "dowel", "dado", "rabbet", "biscuit", "confirmat", "cam_lock", "pocket_screw", "screw", "other"]
        )
        form.addRow("Joint type:", self.joint_combo)

        filter_btn = QPushButton("Suggest")
        filter_btn.clicked.connect(self._refresh_suggestions)
        form.addRow(filter_btn)
        layout.addLayout(form)

        # Action buttons for persistence / editing
        action_row = QHBoxLayout()
        add_btn = QPushButton("Add Rule\u2026")
        add_btn.clicked.connect(self._add_rule)
        action_row.addWidget(add_btn)

        remove_btn = QPushButton("Remove Selected")
        remove_btn.clicked.connect(self._remove_selected)
        action_row.addWidget(remove_btn)

        edit_btn = QPushButton("Edit Selected…")
        edit_btn.clicked.connect(self._edit_selected)
        action_row.addWidget(edit_btn)

        dup_btn = QPushButton("Duplicate Selected")
        dup_btn.clicked.connect(self._duplicate_selected)
        action_row.addWidget(dup_btn)

        action_row.addStretch()

        save_btn = QPushButton("Save\u2026")
        save_btn.clicked.connect(self._save)
        action_row.addWidget(save_btn)

        load_btn = QPushButton("Load\u2026")
        load_btn.clicked.connect(self._load)
        action_row.addWidget(load_btn)

        import_btn = QPushButton("Import Rules\u2026")
        import_btn.clicked.connect(self._import_rules)
        action_row.addWidget(import_btn)

        paste_btn = QPushButton("Paste JSON\u2026")
        paste_btn.clicked.connect(self._paste_import)
        action_row.addWidget(paste_btn)

        export_btn = QPushButton("Export Rules\u2026")
        export_btn.clicked.connect(self._export_rules)
        action_row.addWidget(export_btn)

        preview_btn = QPushButton("Preview Positions…")
        preview_btn.setToolTip("Show suggested fastener centre positions along an edge for the selected rule")
        preview_btn.clicked.connect(self._preview_positions)
        action_row.addWidget(preview_btn)

        gen_btn = QPushButton("Generate Holes…")
        gen_btn.setToolTip("Generate Hole features along an edge using the selected rule")
        gen_btn.clicked.connect(self._generate_holes)
        action_row.addWidget(gen_btn)

        gen_edge_btn = QPushButton("Generate from Edge…")
        gen_edge_btn.setToolTip("Generate holes from the currently selected viewport edge using the selected rule")
        gen_edge_btn.clicked.connect(self._generate_from_edge)
        action_row.addWidget(gen_edge_btn)

        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self._reset_defaults)
        action_row.addWidget(reset_btn)
        layout.addLayout(action_row)

        # Results table
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Name", "Type", "Strength", "Thickness", "Fastener", "Materials"]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        self.status_label = QLabel()
        layout.addWidget(self.status_label)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._refresh_suggestions()

    def _refresh_suggestions(self) -> None:
        cat = self.material_combo.currentText()
        material_category = None if cat == "(any)" else cat

        thickness = from_display(self.thickness_spin.value())
        thickness_filter = None if thickness <= 0 else thickness

        jt = self.joint_combo.currentText()
        joint_type = None if jt == "(any)" else jt

        suggestions = self.rules.suggest(
            material_category=material_category,
            thickness=thickness_filter,
            joint_type=joint_type,
            limit=20,
        )

        self.table.setRowCount(len(suggestions))
        self._row_to_id = []
        for row, rule in enumerate(suggestions):
            self._row_to_id.append(rule.get("id"))
            self.table.setItem(row, 0, QTableWidgetItem(rule.get("name", "")))
            self.table.setItem(row, 1, QTableWidgetItem(rule.get("joint_type", "")))
            self.table.setItem(row, 2, QTableWidgetItem(str(rule.get("strength_rating", ""))))
            unit = get_display_unit()
            min_t = rule.get("min_thickness")
            max_t = rule.get("max_thickness")
            min_d = to_display(min_t, unit) if min_t is not None else None
            max_d = to_display(max_t, unit) if max_t is not None else None
            thick_str = f"{min_d or '\u2013'}\u2013{max_d or '\u2013'}{unit_suffix(unit)}"
            self.table.setItem(row, 3, QTableWidgetItem(thick_str))
            dia = rule.get("fastener_diameter")
            length = rule.get("fastener_length")
            fast_str = ""
            if dia is not None:
                fast_str = f"\u00d8{dia}"
                if length is not None:
                    fast_str += f" \u00d7 {length} mm"
            self.table.setItem(row, 4, QTableWidgetItem(fast_str))
            mats = ", ".join(rule.get("preferred_materials") or [])
            self.table.setItem(row, 5, QTableWidgetItem(mats))

        self.table.resizeColumnsToContents()
        path_hint = f"  [{self._current_path}]" if self._current_path else ""
        self.status_label.setText(
            f"{len(suggestions)} matching rule(s) from '{self.rules.name}' "
            f"({len(self.rules.rules)} total).{path_hint}"
        )

    def _add_rule(self) -> None:
        name, ok = QInputDialog.getText(self, "Add Rule", "Rule name:")
        if not ok or not name.strip():
            return
        types = [
            "dowel", "dado", "rabbet", "biscuit", "confirmat",
            "cam_lock", "pocket_screw", "screw", "other",
        ]
        joint_type, ok = QInputDialog.getItem(self, "Add Rule", "Joint type:", types, 0, False)
        if not ok or not joint_type:
            return
        try:
            self.rules.add_rule({"name": name.strip(), "joint_type": joint_type})
            self._refresh_suggestions()
        except Exception as exc:
            QMessageBox.warning(self, "Add Failed", str(exc))

    def _edit_selected(self) -> None:
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()})
        if len(rows) != 1:
            QMessageBox.information(self, "Edit", "Select exactly one row to edit.")
            return
        row = rows[0]
        if not (0 <= row < len(self._row_to_id)):
            return
        rid = self._row_to_id[row]
        rule = self.rules.get_rule(rid) if rid else None
        if not rule:
            return
        dlg = _RuleEditDialog(self, rule)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            updates = dlg.get_updates()
            try:
                self.rules.update_rule(rid, updates)
                self._refresh_suggestions()
            except Exception as exc:
                QMessageBox.warning(self, "Edit Failed", str(exc))

    def _duplicate_selected(self) -> None:
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()})
        if len(rows) != 1:
            QMessageBox.information(self, "Duplicate", "Select exactly one row to duplicate.")
            return
        row = rows[0]
        if not (0 <= row < len(self._row_to_id)):
            return
        rid = self._row_to_id[row]
        if not rid:
            return
        try:
            new_rule = self.rules.duplicate_rule(rid)
            if new_rule:
                self._refresh_suggestions()
            else:
                QMessageBox.warning(self, "Duplicate", "Could not find the selected rule.")
        except Exception as exc:
            QMessageBox.warning(self, "Duplicate Failed", str(exc))

    def _remove_selected(self) -> None:

        rows = sorted({idx.row() for idx in self.table.selectedIndexes()}, reverse=True)
        if not rows:
            QMessageBox.information(self, "Remove", "Select one or more rows first.")
            return
        removed = 0
        for row in rows:
            if 0 <= row < len(self._row_to_id):
                rid = self._row_to_id[row]
                if rid and self.rules.remove_rule(rid):
                    removed += 1
        if removed:
            self._refresh_suggestions()

    def _save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Joinery Rules", self._current_path or "joinery_rules.json",
            "JSON files (*.json);;All files (*)"
        )
        if not path:
            return
        try:
            self.rules.save_to_file(path)
            self._current_path = path
            self._refresh_suggestions()
            QMessageBox.information(self, "Saved", f"Rules saved to {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Save Failed", str(exc))

    def _load(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Load Joinery Rules", self._current_path or "",
            "JSON files (*.json);;All files (*)"
        )
        if not path:
            return
        try:
            self.rules = JoineryRules.load_from_file(path)
            self._current_path = path
            self._refresh_suggestions()
            QMessageBox.information(self, "Loaded", f"Rules loaded from {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Load Failed", str(exc))

    def _import_rules(self) -> None:
        """Load a JSON file containing a list of rule dicts and bulk-import them."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Joinery Rules (JSON list)",
            self._current_path or "",
            "JSON files (*.json);;All files (*)"
        )
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            self._do_bulk_import(data)
        except Exception as exc:
            QMessageBox.critical(self, "Import Failed", str(exc))

    def _paste_import(self) -> None:
        """Paste a JSON list of rules and bulk-import them."""
        text, ok = QInputDialog.getMultiLineText(
            self, "Paste JSON Rules",
            "Paste a JSON array of rule objects:",
            ""
        )
        if not ok or not text.strip():
            return
        try:
            data = json.loads(text)
            self._do_bulk_import(data)
        except Exception as exc:
            QMessageBox.critical(self, "Import Failed", str(exc))

    def _do_bulk_import(self, data) -> None:
        if not isinstance(data, list):
            raise ValueError("Expected a JSON array of rule objects")
        reply = QMessageBox.question(
            self, "Overwrite existing?",
            "Overwrite rules that have the same name?\n"
            "(No = skip duplicates; invalid entries will be skipped)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        overwrite = reply == QMessageBox.StandardButton.Yes
        summary = self.rules.import_rules(
            data, overwrite=overwrite, skip_invalid=True
        )
        self._refresh_suggestions()
        msg = (
            f"Added: {summary['added']}\n"
            f"Updated: {summary['updated']}\n"
            f"Skipped: {summary['skipped']}"
        )
        if summary.get("errors"):
            msg += f"\n\nErrors ({len(summary['errors'])}):\n" + "\n".join(summary["errors"][:5])
            if len(summary["errors"]) > 5:
                msg += "\n..."
        QMessageBox.information(self, "Import Complete", msg)

    def _export_rules(self) -> None:
        """Export the current rules as a plain JSON list for round-trip import."""
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Joinery Rules (JSON list)",
            self._current_path or "joinery_rules_list.json",
            "JSON files (*.json);;All files (*)"
        )
        if not path:
            return
        try:
            rules_list = self.rules.export_rules_list()
            with open(path, "w", encoding="utf-8") as f:
                json.dump(rules_list, f, indent=2)
            QMessageBox.information(
                self, "Exported",
                f"Exported {len(rules_list)} rule(s) as a JSON list to {path}\n"
                "(suitable for Import Rules… / Paste JSON…)"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", str(exc))

    def _preview_positions(self) -> None:
        """Prompt for edge length and show suggested fastener positions for the selected rule."""
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()})
        if len(rows) != 1:
            QMessageBox.information(self, "Preview Positions", "Select exactly one rule first.")
            return
        row = rows[0]
        if not (0 <= row < len(self._row_to_id)):
            return
        rid = self._row_to_id[row]
        rule = self.rules.get_rule(rid) if rid else None
        if not rule:
            QMessageBox.warning(self, "Preview Positions", "Could not find the selected rule.")
            return

        unit = get_display_unit()
        default_len = to_display(200.0, unit)
        length_display, ok = QInputDialog.getDouble(
            self,
            "Edge Length",
            f"Edge length{unit_suffix(unit)}:",
            default_len,
            0.0,
            to_display(5000.0, unit),
            3 if unit == "in" else 1,
        )
        if not ok:
            return
        length_mm = from_display(length_display, unit)

        positions = self.rules.suggest_fastener_positions(length_mm, rule_id=rid)
        if not positions:
            QMessageBox.information(
                self,
                "Fastener Positions",
                f"No positions for '{rule.get('name', '')}' on a {length_display:.3g}{unit_suffix(unit)} edge.\n"
                "(Rule may lack spacing/edge_distance, or the edge is too short.)",
            )
            return

        # Format positions in display units
        pos_display = [to_display(p, unit) for p in positions]
        pos_str = ", ".join(f"{p:.3g}" for p in pos_display)
        spacing = rule.get("spacing")
        edge = rule.get("edge_distance")
        detail = []
        if spacing is not None:
            detail.append(f"spacing {to_display(spacing, unit):.3g}{unit_suffix(unit)}")
        if edge is not None:
            detail.append(f"edge {to_display(edge, unit):.3g}{unit_suffix(unit)}")
        detail_str = " (" + ", ".join(detail) + ")" if detail else ""

        QMessageBox.information(
            self,
            "Fastener Positions",
            f"Suggested centres for '{rule.get('name', '')}'{detail_str}\n"
            f"on a {length_display:.3g}{unit_suffix(unit)} edge ({len(positions)} fastener(s)):\n\n"
            f"{pos_str}{unit_suffix(unit)}",
        )


    def _generate_holes(self) -> None:
        """Prompt for edge length and generate Hole features for the selected rule."""
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()})
        if len(rows) != 1:
            QMessageBox.information(self, "Generate Holes", "Select exactly one rule first.")
            return
        row = rows[0]
        if not (0 <= row < len(self._row_to_id)):
            return
        rid = self._row_to_id[row]
        rule = self.rules.get_rule(rid) if rid else None
        if not rule:
            QMessageBox.warning(self, "Generate Holes", "Could not find the selected rule.")
            return

        unit = get_display_unit()
        default_len = to_display(200.0, unit)
        length_display, ok = QInputDialog.getDouble(
            self,
            "Edge Length",
            f"Edge length{unit_suffix(unit)}:",
            default_len,
            0.0,
            to_display(5000.0, unit),
            3 if unit == "in" else 1,
        )
        if not ok:
            return
        length_mm = from_display(length_display, unit)

        through, ok = QInputDialog.getItem(
            self, "Hole Extent", "Extent:", ["blind", "through_all"], 0, False
        )
        if not ok:
            return
        through_all = through == "through_all"

        holes = self.rules.generate_hole_features(
            length_mm, rule_id=rid, through_all=through_all
        )
        if not holes:
            QMessageBox.information(
                self, "Generate Holes",
                "No holes generated (rule may lack spacing or edge is too short)."
            )
            return

        self._add_holes_to_part(holes, rule.get("name", "Joinery"))

    def _generate_from_edge(self) -> None:
        """Generate holes from currently selected viewport edges (supports multiple disconnected components)."""
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()})
        if len(rows) != 1:
            QMessageBox.information(self, "Generate from Edge", "Select exactly one rule first.")
            return
        row = rows[0]
        if not (0 <= row < len(self._row_to_id)):
            return
        rid = self._row_to_id[row]
        rule = self.rules.get_rule(rid) if rid else None
        if not rule:
            QMessageBox.warning(self, "Generate from Edge", "Could not find the selected rule.")
            return

        parent = self.parent()
        if not parent or not hasattr(parent, "viewport"):
            QMessageBox.information(self, "No Viewport", "Cannot access viewport selection.")
            return
        vp = parent.viewport
        if not vp.selected_edge_indices:
            QMessageBox.information(
                self, "No Edge",
                "Select an edge in the viewport first (Edge selection mode)."
            )
            return

        data = vp._active_mesh_world()
        if data is None:
            QMessageBox.warning(self, "No Mesh", "No mesh available for edge extraction.")
            return
        _, _, obj = data
        mesh = obj.mesh

        from pymodeler.core.sketch import edge_geometries_from_selection
        geoms = edge_geometries_from_selection(mesh, list(vp.selected_edge_indices))
        if not geoms:
            QMessageBox.warning(
                self, "No Edge Geometry",
                "Selected edges do not form any usable open chain or closed loop."
            )
            return

        through, ok = QInputDialog.getItem(
            self, "Hole Extent", "Extent:", ["blind", "through_all"], 0, False
        )
        if not ok:
            return
        through_all = through == "through_all"

        all_holes = []
        for geom in geoms:
            holes = self.rules.generate_hole_features(
                length=geom["length"],
                start=geom["start"],
                direction=geom["direction"],
                polyline=geom.get("polyline"),
                closed=geom.get("closed", False),
                rule_id=rid,
                through_all=through_all,
            )
            all_holes.extend(holes)

        if not all_holes:
            QMessageBox.information(
                self, "Generate from Edge",
                f"No holes generated for the {len(geoms)} component(s)."
            )
            return

        self._add_holes_to_part(all_holes, rule.get("name", "Joinery"))

    def _add_holes_to_part(self, holes, rule_name: str) -> None:
        """Add generated HoleFeatures to the active Part if available."""
        parent = self.parent()
        part = getattr(parent, "current_part", None) if parent else None
        if part is None or not hasattr(part, "feature_history"):
            QMessageBox.information(
                self, "Holes Generated",
                f"Generated {len(holes)} hole(s) for '{rule_name}' but no active Part to add them to."
            )
            return
        hist = part.feature_history
        for h in holes:
            hist.add_hole(h)
        # Refresh UI if present
        if parent and hasattr(parent, "feature_tree"):
            parent.feature_tree.refresh()
        QMessageBox.information(
            self, "Holes Added",
            f"Added {len(holes)} hole feature(s) for '{rule_name}' to the active Part."
        )

    def _reset_defaults(self) -> None:
        reply = QMessageBox.question(
            self, "Reset",
            "Replace current rules with the built-in defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.rules = create_default_joinery_rules()
            self._current_path = None
            self._refresh_suggestions()


def show_joinery_rules_dialog(parent: Optional[QWidget] = None) -> None:
    """Convenience launcher."""
    dlg = JoineryRulesDialog(parent)
    dlg.exec()


class _RuleEditDialog(QDialog):
    """Simple form to edit the main fields of a single joinery rule."""

    JOINT_TYPES = [
        "dowel", "dado", "rabbet", "biscuit", "confirmat",
        "cam_lock", "pocket_screw", "screw", "other",
    ]
    MATERIALS = ["wood", "composite", "metal", "plastic", "other"]

    def __init__(self, parent: Optional[QWidget], rule: dict) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Edit Rule: {rule.get('name', '')}")
        self.resize(420, 480)
        self._original = dict(rule)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit(rule.get("name", ""))
        form.addRow("Name:", self.name_edit)

        self.type_combo = QComboBox()
        self.type_combo.addItems(self.JOINT_TYPES)
        jt = rule.get("joint_type", "other")
        if jt in self.JOINT_TYPES:
            self.type_combo.setCurrentText(jt)
        form.addRow("Joint type:", self.type_combo)

        self.desc_edit = QLineEdit(rule.get("description", ""))
        form.addRow("Description:", self.desc_edit)

        unit = get_display_unit()
        self.min_thick = QDoubleSpinBox()
        self.min_thick.setRange(0.0, to_display(200.0, unit))
        self.min_thick.setSpecialValueText("(none)")
        self.min_thick.setValue(to_display(rule.get("min_thickness") or 0.0, unit))
        self.min_thick.setSuffix(unit_suffix(unit))
        self.min_thick.setDecimals(3 if unit == "in" else 1)
        form.addRow("Min thickness:", self.min_thick)

        self.max_thick = QDoubleSpinBox()
        self.max_thick.setRange(0.0, to_display(200.0, unit))
        self.max_thick.setSpecialValueText("(none)")
        self.max_thick.setValue(to_display(rule.get("max_thickness") or 0.0, unit))
        self.max_thick.setSuffix(unit_suffix(unit))
        self.max_thick.setDecimals(3 if unit == "in" else 1)
        form.addRow("Max thickness:", self.max_thick)

        self.dia = QDoubleSpinBox()
        self.dia.setRange(0.0, to_display(100.0, unit))
        self.dia.setSpecialValueText("(none)")
        self.dia.setValue(to_display(rule.get("fastener_diameter") or 0.0, unit))
        self.dia.setSuffix(unit_suffix(unit))
        self.dia.setDecimals(3 if unit == "in" else 1)
        form.addRow("Fastener Ø:", self.dia)

        self.length = QDoubleSpinBox()
        self.length.setRange(0.0, to_display(300.0, unit))
        self.length.setSpecialValueText("(none)")
        self.length.setValue(to_display(rule.get("fastener_length") or 0.0, unit))
        self.length.setSuffix(unit_suffix(unit))
        self.length.setDecimals(3 if unit == "in" else 1)
        form.addRow("Fastener length:", self.length)

        self.spacing = QDoubleSpinBox()
        self.spacing.setRange(0.0, to_display(500.0, unit))
        self.spacing.setSpecialValueText("(none)")
        self.spacing.setValue(to_display(rule.get("spacing") or 0.0, unit))
        self.spacing.setSuffix(unit_suffix(unit))
        self.spacing.setDecimals(3 if unit == "in" else 1)
        form.addRow("Spacing:", self.spacing)

        self.edge = QDoubleSpinBox()
        self.edge.setRange(0.0, to_display(200.0, unit))
        self.edge.setSpecialValueText("(none)")
        self.edge.setValue(to_display(rule.get("edge_distance") or 0.0, unit))
        self.edge.setSuffix(unit_suffix(unit))
        self.edge.setDecimals(3 if unit == "in" else 1)
        form.addRow("Edge distance:", self.edge)

        self.strength = QSpinBox()
        self.strength.setRange(1, 5)
        self.strength.setValue(int(rule.get("strength_rating", 3)))
        form.addRow("Strength (1-5):", self.strength)

        self.machining = QCheckBox("Requires machining")
        self.machining.setChecked(bool(rule.get("requires_machining", True)))
        form.addRow(self.machining)

        # Preferred materials as multi-select checkboxes
        mats_layout = QHBoxLayout()
        self.mat_checks = {}
        preferred = set(rule.get("preferred_materials") or [])
        for m in self.MATERIALS:
            cb = QCheckBox(m)
            cb.setChecked(m in preferred)
            self.mat_checks[m] = cb
            mats_layout.addWidget(cb)
        form.addRow("Preferred materials:", mats_layout)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_updates(self) -> dict:
        """Return a dict of fields to apply via JoineryRules.update_rule."""
        preferred = [m for m, cb in self.mat_checks.items() if cb.isChecked()]

        def from_spin(spin: QDoubleSpinBox) -> Optional[float]:
            v = spin.value()
            return None if v <= 0 else from_display(v)

        return {
            "name": self.name_edit.text().strip(),
            "joint_type": self.type_combo.currentText(),
            "description": self.desc_edit.text(),
            "min_thickness": from_spin(self.min_thick),
            "max_thickness": from_spin(self.max_thick),
            "fastener_diameter": from_spin(self.dia),
            "fastener_length": from_spin(self.length),
            "spacing": from_spin(self.spacing),
            "edge_distance": from_spin(self.edge),
            "strength_rating": self.strength.value(),
            "requires_machining": self.machining.isChecked(),
            "preferred_materials": preferred or ["wood"],
        }
