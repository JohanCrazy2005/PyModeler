"""Joinery Rules viewer and suggester dialog.

Displays the joinery rule library and lets the user filter
suggestions by material category and stock thickness.
Supports save / load of user-edited rule libraries as JSON,
plus simple add / remove / reset.
"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core.joinery import JoineryRules, create_default_joinery_rules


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

        self.thickness_spin = QDoubleSpinBox()
        self.thickness_spin.setRange(0.0, 100.0)
        self.thickness_spin.setValue(18.0)
        self.thickness_spin.setSuffix(" mm")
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

        action_row.addStretch()

        save_btn = QPushButton("Save\u2026")
        save_btn.clicked.connect(self._save)
        action_row.addWidget(save_btn)

        load_btn = QPushButton("Load\u2026")
        load_btn.clicked.connect(self._load)
        action_row.addWidget(load_btn)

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

        thickness = self.thickness_spin.value()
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
            min_t = rule.get("min_thickness")
            max_t = rule.get("max_thickness")
            thick_str = f"{min_t or '\u2013'}\u2013{max_t or '\u2013'} mm"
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
