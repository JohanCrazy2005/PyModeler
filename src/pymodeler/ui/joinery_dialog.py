"""Joinery Rules viewer and suggester dialog.

Displays the default joinery rule library and lets the user filter
suggestions by material category and stock thickness.
"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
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
        self.resize(720, 520)
        self.rules = rules or create_default_joinery_rules()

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
        for row, rule in enumerate(suggestions):
            self.table.setItem(row, 0, QTableWidgetItem(rule.get("name", "")))
            self.table.setItem(row, 1, QTableWidgetItem(rule.get("joint_type", "")))
            self.table.setItem(row, 2, QTableWidgetItem(str(rule.get("strength_rating", ""))))
            min_t = rule.get("min_thickness")
            max_t = rule.get("max_thickness")
            thick_str = f"{min_t or '–'}–{max_t or '–'} mm"
            self.table.setItem(row, 3, QTableWidgetItem(thick_str))
            dia = rule.get("fastener_diameter")
            length = rule.get("fastener_length")
            fast_str = ""
            if dia is not None:
                fast_str = f"Ø{dia}"
                if length is not None:
                    fast_str += f" × {length} mm"
            self.table.setItem(row, 4, QTableWidgetItem(fast_str))
            mats = ", ".join(rule.get("preferred_materials") or [])
            self.table.setItem(row, 5, QTableWidgetItem(mats))

        self.table.resizeColumnsToContents()
        self.status_label.setText(
            f"{len(suggestions)} matching rule(s) from '{self.rules.name}' "
            f"({len(self.rules.rules)} total)."
        )


def show_joinery_rules_dialog(parent: Optional[QWidget] = None) -> None:
    """Convenience launcher."""
    dlg = JoineryRulesDialog(parent)
    dlg.exec()
