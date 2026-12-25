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

    # ... (rest of the methods remain unchanged from previous version)
