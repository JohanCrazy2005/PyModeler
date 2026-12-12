"""Feature tree / timeline UI for PyModeler.

Displays FeatureHistory items, property panel, visual suppression after rollback marker,
and context menu to set the rollback marker.
"""

from __future__ import annotations

from typing import Optional, Union

from PyQt6.QtCore import Qt, pyqtSignal, QStringListModel, QSettings
from PyQt6.QtGui import QAction, QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QCompleter,
    QFormLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core import (
    ChamferFeature,
    ExtrudeFeature,
    FeatureHistory,
    FilletFeature,
    HoleFeature,
    LoftFeature,
    ParameterStore,
    PatternFeature,
    RevolveFeature,
    ShellFeature,
    SweepFeature,
)
from pymodeler.core.flange_feature import BaseFlangeFeature, ContourFlangeFeature, EdgeFlangeFeature
from pymodeler.core.parameters import expand_unit_suffixes


class FeatureTreeWidget(QListWidget):
    """List showing features from a FeatureHistory with rollback support."""

    feature_selected = pyqtSignal(object)  # feature or None
    rollback_changed = pyqtSignal()  # emitted when marker is set
    open_sketch_requested = pyqtSignal(str)  # sketch_id

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.history: Optional[FeatureHistory] = None
        self.itemSelectionChanged.connect(self._on_selection)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

    def set_history(self, history: FeatureHistory) -> None:
        self.history = history
        self.refresh()

    def refresh(self) -> None:
        self.blockSignals(True)
        self.clear()
        if self.history is not None:
            active = self.history.get_active_count()
            for i, fdict in enumerate(self.history.features):
                name = fdict.get("name", fdict.get("type", "Feature"))
                ftype = fdict.get("type", "?")
                text = f"{name} ({ftype})"
                item = QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, i)
                suppressed = fdict.get("suppressed", False)
                rolled = self.history.rollback_marker is not None and i >= self.history.rollback_marker
                if suppressed or rolled:
                    item.setText(f"{text} [suppressed]")
                    item.setForeground(QColor(140, 140, 140))
                self.addItem(item)
        self.blockSignals(False)

    def _on_selection(self) -> None:
        items = self.selectedItems()
        if items and self.history is not None:
            idx = items[0].data(Qt.ItemDataRole.UserRole)
            fdict = self.history.features[idx]
            ftype = fdict.get("type")
            if ftype == "extrude":
                feat = ExtrudeFeature.from_dict(fdict)
            elif ftype == "revolve":
                feat = RevolveFeature.from_dict(fdict)
            elif ftype == "hole":
                feat = HoleFeature.from_dict(fdict)
            elif ftype == "fillet":
                feat = FilletFeature.from_dict(fdict)
            elif ftype == "chamfer":
                feat = ChamferFeature.from_dict(fdict)
            elif ftype == "shell":
                feat = ShellFeature.from_dict(fdict)
            elif ftype == "sweep":
                feat = SweepFeature.from_dict(fdict)
            elif ftype == "loft":
                feat = LoftFeature.from_dict(fdict)
            elif ftype == "pattern":
                feat = PatternFeature.from_dict(fdict)
            elif ftype == "flange":
                feat = BaseFlangeFeature.from_dict(fdict)
            elif ftype == "edge_flange":
                feat = EdgeFlangeFeature.from_dict(fdict)
            elif ftype == "contour_flange":
                feat = ContourFlangeFeature.from_dict(fdict)
            elif ftype == "sketch":
                feat = fdict
            else:
                feat = None
            self.feature_selected.emit(feat)
        else:
            self.feature_selected.emit(None)

    def _show_context_menu(self, pos) -> None:
        if self.history is None:
            return
        item = self.itemAt(pos)
        menu = QMenu(self)
        if item is not None:
            idx = item.data(Qt.ItemDataRole.UserRole)
            fdict = self.history.features[idx]
            ftype = fdict.get("type")
            if ftype == "sketch":
                edit_sk = QAction("Edit Sketch", self)
                edit_sk.triggered.connect(lambda: self.open_sketch_requested.emit(fdict.get("sketch_id", "")))
                menu.addAction(edit_sk)
                menu.addSeparator()
            is_sup = fdict.get("suppressed", False)
            sup_action = QAction("Unsuppress" if is_sup else "Suppress", self)
            sup_action.triggered.connect(lambda: self._toggle_suppress(idx))
            menu.addAction(sup_action)
            rename_action = QAction("Rename…", self)
            rename_action.triggered.connect(lambda: self._rename_feature(idx))
            menu.addAction(rename_action)
            menu.addSeparator()
            roll_here = QAction(f"Roll to here (after feature {idx + 1})", self)
            roll_here.triggered.connect(lambda: self._set_rollback(idx + 1))
            menu.addAction(roll_here)
        roll_end = QAction("Roll to end (all active)", self)
        roll_end.triggered.connect(lambda: self._set_rollback(None))
        menu.addAction(roll_end)
        menu.exec(self.mapToGlobal(pos))

    def _toggle_suppress(self, idx: int) -> None:
        if self.history is None or idx < 0 or idx >= len(self.history.features):
            return
        f = self.history.features[idx]
        f["suppressed"] = not f.get("suppressed", False)
        self.refresh()
        self.rollback_changed.emit()

    def _rename_feature(self, idx: int) -> None:
        if self.history is None or idx < 0 or idx >= len(self.history.features):
            return
        from PyQt6.QtWidgets import QInputDialog
        f = self.history.features[idx]
        current = f.get("name", "")
        new_name, ok = QInputDialog.getText(self, "Rename Feature", "New name:", text=current)
        if ok and new_name.strip():
            f["name"] = new_name.strip()
            self.refresh()
            self.rollback_changed.emit()

    def _set_rollback(self, index: Optional[int]) -> None:
        if self.history is None:
            return
        self.history.set_rollback(index)
        self.refresh()
        self.rollback_changed.emit()


class PropertyPanel(QWidget):
    """Simple property editor for Extrude / Revolve / Hole / Fillet / Chamfer / Shell features."""

    properties_changed = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Properties"))

        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.editingFinished.connect(self._apply)
        form.addRow("Name:", self.name_edit)

        self.distance_edit = QLineEdit()
        self.distance_edit.setPlaceholderText("number, param, or 10 mm / 30 deg")
        # Detailed hover docs for expression fields
        expr_help = (
            "Supported expressions:\n"
            "• Numbers, parameters, + - * / ** ( )\n"
            "• Functions (trig in degrees): sin cos tan asin acos atan atan2 sqrt abs min max floor ceil round exp log log10 hypot pow\n"
            "• Radians variants: sin_rad cos_rad tan_rad\n"
            "• Unit helpers: in_to_mm mm_to_in deg_to_rad rad_to_deg\n"
            "• Constants: pi e\n"
            "• Unit suffixes: 10 mm, 2 in, 30 deg, 0.5 rad (converted to base mm/deg)\n"
            "Live preview appears below; invalid expressions show a red border.\n"
            "Display units toggle (mm/in) adds an inch equivalent when selected."
        )
        self.distance_edit.setToolTip(expr_help)
        self.distance_edit.editingFinished.connect(self._apply)
        form.addRow("Distance / Angle / Diameter / Radius / Thickness:", self.distance_edit)

        self.offset_edit = QLineEdit()
        self.offset_edit.setPlaceholderText("start offset, depth, distance2, angle, or 2 in")
        self.offset_edit.setToolTip(expr_help)
        self.offset_edit.editingFinished.connect(self._apply)
        form.addRow("Offset / Depth / Secondary:", self.offset_edit)

        self.direction_edit = QLineEdit()
        self.direction_edit.setPlaceholderText("x,y,z (hole direction) or inside/outside/both (shell)")
        self.direction_edit.editingFinished.connect(self._apply)
        form.addRow("Direction:", self.direction_edit)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["equal_distance", "two_distance", "distance_angle"])
        self.mode_combo.currentTextChanged.connect(self._apply)
        form.addRow("Chamfer Mode:", self.mode_combo)

        self.selection_edit = QLineEdit()
        self.selection_edit.setPlaceholderText("comma-separated edge/face indices or IDs (e.g. 0,1,3 or e1,e2)")
        self.selection_edit.editingFinished.connect(self._apply)
        form.addRow("Edges / Faces:", self.selection_edit)

        self.sketch_label = QLabel()
        form.addRow("Sketch ID:", self.sketch_label)

        # Display unit preference (affects expression feedback)
        self.display_unit = "mm"
        self.unit_combo = QComboBox()
        self.unit_combo.addItems(["mm (base)", "in (display)"])
        self.unit_combo.setToolTip(
            "Display preference for live expression feedback.\n"
            "Base unit remains millimeters; 'in' also shows the equivalent in inches.\n"
            "Preference is persisted across sessions."
        )
        # Load persisted preference
        settings = QSettings("PyModeler", "PyModeler")
        saved_unit = settings.value("display_unit", "mm")
        if saved_unit == "in":
            self.unit_combo.setCurrentIndex(1)
            self.display_unit = "in"
        else:
            self.unit_combo.setCurrentIndex(0)
            self.display_unit = "mm"
        self.unit_combo.currentIndexChanged.connect(self._on_display_unit_changed)
        form.addRow("Display units:", self.unit_combo)

        layout.addLayout(form)

        self.expr_feedback = QLabel("")
        self.expr_feedback.setWordWrap(True)
        self.expr_feedback.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(self.expr_feedback)

        # Completers for parameter / function / unit suggestions on expression fields
        self._expr_completer_model = QStringListModel()
        self._expr_completer = QCompleter(self._expr_completer_model, self)
        self._expr_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._expr_completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        for edit in (self.distance_edit, self.offset_edit, self.direction_edit):
            edit.setCompleter(self._expr_completer)
        self.distance_edit.textChanged.connect(lambda: self._update_expr_feedback(self.distance_edit))
        self.offset_edit.textChanged.connect(lambda: self._update_expr_feedback(self.offset_edit))

        self.apply_btn = QPushButton("Apply")
        self.apply_btn.clicked.connect(self._apply)
        layout.addWidget(self.apply_btn)

        self.flat_pattern_btn = QPushButton("Preview Contour Flat Pattern…")
        self.flat_pattern_btn.setVisible(False)
        self.flat_pattern_btn.clicked.connect(self._preview_contour_flat_pattern)
        layout.addWidget(self.flat_pattern_btn)
        layout.addStretch()

        self._contour_flat_dialog = None
        self.properties_changed.connect(self._refresh_open_flat_dialog)

        self.current_feature: Optional[
            Union[
                ExtrudeFeature,
                RevolveFeature,
                HoleFeature,
                FilletFeature,
                ChamferFeature,
                ShellFeature,
                SweepFeature,
                LoftFeature,
                PatternFeature,
                BaseFlangeFeature,
                EdgeFlangeFeature,
                ContourFlangeFeature,
                dict,
            ]
        ] = None
        self.history: Optional[FeatureHistory] = None
        self.parameters: Optional[ParameterStore] = None

    def set_context(
        self,
        history: Optional[FeatureHistory],
        parameters: Optional[ParameterStore],
    ) -> None:
        self.history = history
        self.parameters = parameters
        self._refresh_completer()

    def _refresh_completer(self) -> None:
        """Populate expression completer with parameter names, math funcs, constants, and unit suffixes."""
        items: list[str] = []
        if self.parameters is not None:
            items.extend(self.parameters.names())
        # Common math functions (from ParameterStore)
        items.extend([
            "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
            "sqrt", "abs", "min", "max", "floor", "ceil", "round",
            "exp", "log", "log10", "hypot", "pow",
            "sin_rad", "cos_rad", "tan_rad",
            "in_to_mm", "mm_to_in", "deg_to_rad", "rad_to_deg",
            "pi", "e",
        ])
        # Common unit suffixes for quick insertion
        items.extend(["mm", "cm", "m", "in", "inch", "ft", "deg", "rad"])
        # Deduplicate while preserving order
        seen = set()
        unique = []
        for it in items:
            if it not in seen:
                seen.add(it)
                unique.append(it)
        self._expr_completer_model.setStringList(unique)

    def _on_display_unit_changed(self, index: int) -> None:
        """Switch display unit preference, persist it, and refresh current feedback."""
        self.display_unit = "in" if index == 1 else "mm"
        settings = QSettings("PyModeler", "PyModeler")
        settings.setValue("display_unit", self.display_unit)
        # Refresh feedback for the focused or last-edited expression field
        focused = self.focusWidget()
        if isinstance(focused, QLineEdit) and focused in (self.distance_edit, self.offset_edit):
            self._update_expr_feedback(focused)
        else:
            self._update_expr_feedback(self.distance_edit)

    def _update_expr_feedback(self, edit: QLineEdit) -> None:
        """Show live evaluation result or error / function hint for expression fields."""
        text = edit.text().strip()
        if not text or self.parameters is None:
            self.expr_feedback.setText("")
            edit.setStyleSheet("")
            return
        # Function argument hints
        hints = {
            "sin": "sin(angle) — degrees",
            "cos": "cos(angle) — degrees",
            "tan": "tan(angle) — degrees",
            "asin": "asin(x) — returns degrees",
            "acos": "acos(x) — returns degrees",
            "atan": "atan(x) — returns degrees",
            "atan2": "atan2(y, x) — returns degrees",
            "sqrt": "sqrt(x)",
            "abs": "abs(x)",
            "min": "min(a, b, ...)",
            "max": "max(a, b, ...)",
            "floor": "floor(x)",
            "ceil": "ceil(x)",
            "round": "round(x)",
            "exp": "exp(x)",
            "log": "log(x) — natural",
            "log10": "log10(x)",
            "hypot": "hypot(x, y)",
            "pow": "pow(x, y)",
            "sin_rad": "sin_rad(radians)",
            "cos_rad": "cos_rad(radians)",
            "tan_rad": "tan_rad(radians)",
            "in_to_mm": "in_to_mm(inches) → mm",
            "mm_to_in": "mm_to_in(mm) → inches",
            "deg_to_rad": "deg_to_rad(degrees)",
            "rad_to_deg": "rad_to_deg(radians)",
            "pi": "pi ≈ 3.14159",
            "e": "e ≈ 2.71828",
        }
        lower = text.lower().rstrip("(")
        if lower in hints and text.endswith("("):
            self.expr_feedback.setText(f"Hint: {hints[lower]}")
            self.expr_feedback.setStyleSheet("color: #06c; font-size: 11px;")
            edit.setStyleSheet("")
            return
        try:
            expanded = expand_unit_suffixes(text)
            val = self.parameters.evaluate_expression(text)
            unit_note = ""
            if expanded != text:
                short = expanded if len(expanded) <= 48 else expanded[:45] + "..."
                unit_note = f"  (units converted to base mm/deg; {short})"
            display_note = ""
            if self.display_unit == "in":
                in_val = val / 25.4
                display_note = f"  ≈ {in_val:.4g} in"
            self.expr_feedback.setText(f"= {val:.6g}{unit_note}{display_note}")
            self.expr_feedback.setStyleSheet("color: #080; font-size: 11px;")
            edit.setStyleSheet("")  # clear error highlight
        except Exception as e:
            msg = str(e).split("\n")[0][:80]
            self.expr_feedback.setText(f"Error: {msg}")
            self.expr_feedback.setStyleSheet("color: #c00; font-size: 11px;")
            edit.setStyleSheet("border: 1px solid #c00;")  # error highlight

    def show_feature(
        self,
        feature: Optional[
            Union[
                ExtrudeFeature,
                RevolveFeature,
                HoleFeature,
                FilletFeature,
                ChamferFeature,
                ShellFeature,
                SweepFeature,
                LoftFeature,
                PatternFeature,
                BaseFlangeFeature,
                EdgeFlangeFeature,
                ContourFlangeFeature,
                dict,
            ]
        ],
    ) -> None:
        self.current_feature = feature
        if feature is None:
            self.name_edit.clear()
            self.distance_edit.clear()
            self.offset_edit.clear()
            self.direction_edit.clear()
            self.selection_edit.clear()
            self.sketch_label.clear()
            self.mode_combo.setEnabled(False)
            self.selection_edit.setEnabled(False)
            self.flat_pattern_btn.setVisible(False)
            self.setEnabled(False)
            return
        self.setEnabled(True)
        self.flat_pattern_btn.setVisible(isinstance(feature, ContourFlangeFeature))
        if isinstance(feature, dict) and feature.get("type") == "sketch":
            self.name_edit.setText(feature.get("name", "Sketch"))
            self.sketch_label.setText(feature.get("sketch_id", ""))
            self.distance_edit.clear()
            self.distance_edit.setEnabled(False)
            self.offset_edit.clear()
            self.offset_edit.setEnabled(False)
            self.direction_edit.clear()
            self.direction_edit.setEnabled(False)
            self.mode_combo.setEnabled(False)
            self.selection_edit.clear()
            self.selection_edit.setEnabled(False)
            return
        self.name_edit.setText(feature.name)
        self.direction_edit.setEnabled(False)
        self.direction_edit.clear()
        self.offset_edit.setEnabled(False)
        self.offset_edit.clear()
        self.mode_combo.setEnabled(False)
        self.mode_combo.setCurrentText("equal_distance")
        self.selection_edit.setEnabled(False)
        self.selection_edit.clear()

        if isinstance(feature, ExtrudeFeature):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            off = feature.start_offset
            self.offset_edit.setText(str(off) if not isinstance(off, str) else str(off))
            self.offset_edit.setEnabled(True)
            self.sketch_label.setText(feature.sketch_id)
        elif isinstance(feature, RevolveFeature):
            ang = feature.angle
            self.distance_edit.setText(str(ang) if not isinstance(ang, str) else ang)
            self.distance_edit.setEnabled(True)
            self.sketch_label.setText(feature.sketch_id)
        elif isinstance(feature, HoleFeature):
            diam = getattr(feature, "diameter", getattr(feature, "radius", 1.0))
            self.distance_edit.setText(str(diam) if not isinstance(diam, str) else diam)
            self.distance_edit.setEnabled(True)
            depth = getattr(feature, "depth", getattr(feature, "length", ""))
            if depth != "":
                self.offset_edit.setText(str(depth) if not isinstance(depth, str) else depth)
                self.offset_edit.setEnabled(True)
            self.direction_edit.setEnabled(True)
            self.direction_edit.setText(",".join(str(x) for x in getattr(feature, "direction", [0, 0, -1])))
        elif isinstance(feature, FilletFeature):
            rad = feature.radius
            self.distance_edit.setText(str(rad) if not isinstance(rad, str) else rad)
            self.distance_edit.setEnabled(True)
            if feature.edges:
                self.selection_edit.setText(",".join(str(e) for e in feature.edges))
                self.selection_edit.setEnabled(True)
        elif isinstance(feature, ChamferFeature):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            self.mode_combo.setEnabled(True)
            self.mode_combo.setCurrentText(getattr(feature, "mode", "equal_distance"))
            if feature.edges:
                self.selection_edit.setText(",".join(str(e) for e in feature.edges))
                self.selection_edit.setEnabled(True)
        elif isinstance(feature, ShellFeature):
            th = feature.thickness
            self.distance_edit.setText(str(th) if not isinstance(th, str) else th)
            self.distance_edit.setEnabled(True)
            self.direction_edit.setEnabled(True)
            self.direction_edit.setText(getattr(feature, "direction", "inside"))
            if feature.faces:
                self.selection_edit.setText(",".join(str(f) for f in feature.faces))
                self.selection_edit.setEnabled(True)
        elif isinstance(feature, SweepFeature):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            tw = feature.twist
            self.offset_edit.setText(str(tw) if not isinstance(tw, str) else tw)
            self.offset_edit.setEnabled(True)
            self.direction_edit.setEnabled(True)
            self.direction_edit.setText(getattr(feature, "path_type", "line"))
            self.sketch_label.setText(feature.sketch_id)
        elif isinstance(feature, LoftFeature):
            self.sketch_label.setText(getattr(feature, "sketch_ids", [""])[0] if getattr(feature, "sketch_ids", None) else "")
        elif isinstance(feature, PatternFeature):
            cnt = feature.count
            self.distance_edit.setText(str(cnt) if not isinstance(cnt, str) else cnt)
            self.distance_edit.setEnabled(True)
            sp = feature.spacing
            self.offset_edit.setText(str(sp) if not isinstance(sp, str) else sp)
            self.offset_edit.setEnabled(True)
        elif isinstance(feature, BaseFlangeFeature):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            self.sketch_label.setText(feature.sketch_id)
        elif isinstance(feature, EdgeFlangeFeature):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            ang = feature.angle_deg
            self.offset_edit.setText(str(ang) if not isinstance(ang, str) else ang)
            self.offset_edit.setEnabled(True)
        elif isinstance(feature, ContourFlangeFeature):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            ang = feature.angle_deg
            self.offset_edit.setText(str(ang) if not isinstance(ang, str) else ang)
            self.offset_edit.setEnabled(True)
        self._update_expr_feedback(self.distance_edit)
        # Persist / auto-update open non-modal Contour Flat Pattern dialog on feature selection
        self._refresh_open_flat_dialog()

    def _apply(self) -> None:
        if self.current_feature is None or self.history is None:
            return
        name = self.name_edit.text().strip()
        dist_text = self.distance_edit.text().strip()
        off_text = self.offset_edit.text().strip()
        dir_text = self.direction_edit.text().strip()
        sel_text = self.selection_edit.text().strip()
        for fdict in self.history.features:
            if fdict.get("id") == getattr(self.current_feature, "id", None) or (
                isinstance(self.current_feature, dict) and fdict.get("id") == self.current_feature.get("id")
            ):
                if name:
                    fdict["name"] = name
                    if not isinstance(self.current_feature, dict):
                        self.current_feature.name = name
                if isinstance(self.current_feature, dict):
                    break
                if isinstance(self.current_feature, ExtrudeFeature):
                    self.current_feature.distance = dist_text or 10.0
                    self.current_feature.start_offset = off_text or 0.0
                elif isinstance(self.current_feature, RevolveFeature):
                    self.current_feature.angle = dist_text or 360.0
                elif isinstance(self.current_feature, HoleFeature):
                    self.current_feature.diameter = dist_text or 1.0
                    if off_text:
                        self.current_feature.depth = off_text
                    if dir_text:
                        try:
                            parts = [float(x) for x in dir_text.split(",")]
                            if len(parts) == 3:
                                self.current_feature.direction = parts
                        except ValueError:
                            pass
                elif isinstance(self.current_feature, FilletFeature):
                    self.current_feature.radius = dist_text or 1.0
                    if sel_text:
                        try:
                            self.current_feature.edges = [int(x) for x in sel_text.split(",") if x.strip()]
                        except ValueError:
                            pass
                elif isinstance(self.current_feature, ChamferFeature):
                    self.current_feature.distance = dist_text or 1.0
                    self.current_feature.mode = self.mode_combo.currentText()
                    if sel_text:
                        try:
                            self.current_feature.edges = [int(x) for x in sel_text.split(",") if x.strip()]
                        except ValueError:
                            pass
                elif isinstance(self.current_feature, ShellFeature):
                    self.current_feature.thickness = dist_text or 1.0
                    if dir_text in ("inside", "outside", "both"):
                        self.current_feature.direction = dir_text
                    if sel_text:
                        try:
                            self.current_feature.faces = [int(x) for x in sel_text.split(",") if x.strip()]
                        except ValueError:
                            pass
                elif isinstance(self.current_feature, SweepFeature):
                    self.current_feature.distance = dist_text or 10.0
                    self.current_feature.twist = off_text or 0.0
                    if dir_text:
                        self.current_feature.path_type = dir_text
                elif isinstance(self.current_feature, PatternFeature):
                    self.current_feature.count = dist_text or 2
                    self.current_feature.spacing = off_text or 10.0
                elif isinstance(self.current_feature, BaseFlangeFeature):
                    self.current_feature.distance = dist_text or 10.0
                elif isinstance(self.current_feature, EdgeFlangeFeature):
                    self.current_feature.distance = dist_text or 10.0
                    self.current_feature.angle_deg = off_text or 90.0
                elif isinstance(self.current_feature, ContourFlangeFeature):
                    self.current_feature.distance = dist_text or 10.0
                    self.current_feature.angle_deg = off_text or 90.0
                # Persist the updated feature dict back into history
                fdict.update(self.current_feature.to_dict())
                break
        self.history.validate()
        self.properties_changed.emit()

    def _preview_contour_flat_pattern(self) -> None:
        """Open non-modal Contour Flange flat-pattern preview for the current feature."""
        if not isinstance(self.current_feature, ContourFlangeFeature):
            return
        from pymodeler.ui.contour_flange_flat_pattern_dialog import ContourFlangeFlatPatternDialog
        # Close any previous
        if self._contour_flat_dialog is not None:
            self._contour_flat_dialog.close()
        dlg = ContourFlangeFlatPatternDialog(self, feature=self.current_feature)
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        dlg.finished.connect(self._on_flat_dialog_finished)
        self._contour_flat_dialog = dlg
        dlg.show()

    def _on_flat_dialog_finished(self) -> None:
        self._contour_flat_dialog = None

    def _refresh_open_flat_dialog(self) -> None:
        """If the flat-pattern dialog is open, push the latest feature into it."""
        if (
            self._contour_flat_dialog is not None
            and isinstance(self.current_feature, ContourFlangeFeature)
            and hasattr(self._contour_flat_dialog, "update_feature")
        ):
            try:
                self._contour_flat_dialog.update_feature(self.current_feature)
            except Exception:
                pass
