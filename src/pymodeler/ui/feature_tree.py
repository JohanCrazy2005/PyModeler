"""Feature tree / timeline UI for PyModeler.

Displays FeatureHistory items, property panel, visual suppression after rollback marker,
and context menu to set the rollback marker.
"""

from __future__ import annotations

from typing import Optional, Union

from PyQt6.QtCore import Qt, pyqtSignal, QStringListModel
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
        self.distance_edit.editingFinished.connect(self._apply)
        form.addRow("Distance / Angle / Diameter / Radius / Thickness:", self.distance_edit)

        self.offset_edit = QLineEdit()
        self.offset_edit.setPlaceholderText("start offset, depth, distance2, angle, or 2 in")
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

    def _update_expr_feedback(self, edit: QLineEdit) -> None:
        """Show live evaluation result or error / function hint for expression fields."""
        text = edit.text().strip()
        if not text or self.parameters is None:
            self.expr_feedback.setText("")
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
            "in_to_mm": "in_to_mm(inches)",
            "mm_to_in": "mm_to_in(mm)",
            "deg_to_rad": "deg_to_rad(degrees)",
            "rad_to_deg": "rad_to_deg(radians)",
        }
        lower = text.lower().rstrip("(")
        if lower in hints and text.endswith("("):
            self.expr_feedback.setText(f"Hint: {hints[lower]}")
            self.expr_feedback.setStyleSheet("color: #06c; font-size: 11px;")
            return
        try:
            val = self.parameters.evaluate_expression(text)
            self.expr_feedback.setText(f"= {val:.6g}")
            self.expr_feedback.setStyleSheet("color: #080; font-size: 11px;")
        except Exception as e:
            msg = str(e).split("\n")[0][:80]
            self.expr_feedback.setText(f"Error: {msg}")
            self.expr_feedback.setStyleSheet("color: #c00; font-size: 11px;")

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
            self.mode_combo.setCurrentText(feature.mode or "equal_distance")
            if feature.distance2 is not None:
                self.offset_edit.setText(str(feature.distance2) if not isinstance(feature.distance2, str) else feature.distance2)
                self.offset_edit.setEnabled(True)
            if feature.edges:
                self.selection_edit.setText(",".join(str(e) for e in feature.edges))
                self.selection_edit.setEnabled(True)
        elif isinstance(feature, ShellFeature):
            thick = feature.thickness
            self.distance_edit.setText(str(thick) if not isinstance(thick, str) else thick)
            self.distance_edit.setEnabled(True)
            self.direction_edit.setEnabled(True)
            self.direction_edit.setText(getattr(feature, "direction", "inside") or "inside")
        elif isinstance(feature, SweepFeature):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            twist = getattr(feature, "twist", 0.0)
            self.offset_edit.setText(str(twist) if not isinstance(twist, str) else str(twist))
            self.offset_edit.setEnabled(True)
            self.offset_edit.setPlaceholderText("twist angle (deg)")
            self.sketch_label.setText(feature.sketch_id)
            self.direction_edit.setEnabled(True)
            self.direction_edit.setText(feature.path_type)
            self.direction_edit.setPlaceholderText("path_type: polyline/arc/spline")
        elif isinstance(feature, LoftFeature):
            self.sketch_label.setText(",".join(feature.sketch_ids))
            self.distance_edit.setText(str(feature.sections))
            self.distance_edit.setEnabled(True)
            self.distance_edit.setPlaceholderText("sections")
            self.offset_edit.setText(str(feature.resample_count))
            self.offset_edit.setEnabled(True)
            self.offset_edit.setPlaceholderText("resample_count")
        elif isinstance(feature, PatternFeature):
            self.sketch_label.setText(feature.source_feature_id)
            self.distance_edit.setText(str(feature.count) if not isinstance(feature.count, str) else feature.count)
            self.distance_edit.setEnabled(True)
            self.offset_edit.setText(str(feature.spacing) if not isinstance(feature.spacing, str) else feature.spacing)
            self.offset_edit.setEnabled(True)
            self.direction_edit.setEnabled(True)
            self.direction_edit.setText(feature.pattern_type)
            self.direction_edit.setPlaceholderText("pattern_type")
        elif isinstance(feature, BaseFlangeFeature):
            thick = feature.thickness if feature.thickness is not None else ""
            self.distance_edit.setText(str(thick) if thick != "" and not isinstance(thick, str) else str(thick))
            self.distance_edit.setEnabled(True)
            self.sketch_label.setText(feature.sketch_id)
            if feature.rule_name:
                self.direction_edit.setText(feature.rule_name)
                self.direction_edit.setEnabled(True)
                self.direction_edit.setPlaceholderText("rule_name")
        elif isinstance(feature, (EdgeFlangeFeature, ContourFlangeFeature)):
            dist = feature.distance
            self.distance_edit.setText(str(dist) if not isinstance(dist, str) else dist)
            self.distance_edit.setEnabled(True)
            ang = feature.angle_deg
            self.offset_edit.setText(str(ang) if not isinstance(ang, str) else str(ang))
            self.offset_edit.setEnabled(True)
            self.offset_edit.setPlaceholderText("angle_deg")
            if feature.rule_name:
                self.direction_edit.setText(feature.rule_name)
                self.direction_edit.setEnabled(True)
            if isinstance(feature, ContourFlangeFeature):
                self.sketch_label.setText(f"{len(feature.points)} points")
        elif hasattr(feature, "sketch_id"):
            self.sketch_label.setText(getattr(feature, "sketch_id", ""))

    def _preview_contour_flat_pattern(self) -> None:
        """Open a non-modal ContourFlangeFlatPatternDialog for the currently selected contour flange.
        Subsequent PropertyPanel applies auto-refresh the open dialog.
        """
        from pymodeler.ui.contour_flange_flat_pattern_dialog import ContourFlangeFlatPatternDialog
        feat = self.current_feature
        if not isinstance(feat, ContourFlangeFeature):
            return
        # Ensure latest values are applied
        self._apply()
        if self._contour_flat_dialog is None or not self._contour_flat_dialog.isVisible():
            self._contour_flat_dialog = ContourFlangeFlatPatternDialog(self, feature=feat)
            self._contour_flat_dialog.setWindowModality(Qt.WindowModality.NonModal)
            self._contour_flat_dialog.finished.connect(self._on_flat_dialog_finished)
            self._contour_flat_dialog.show()
        else:
            self._contour_flat_dialog.update_feature(feat)
            self._contour_flat_dialog.raise_()
            self._contour_flat_dialog.activateWindow()

    def _on_flat_dialog_finished(self) -> None:
        self._contour_flat_dialog = None

    def _refresh_open_flat_dialog(self) -> None:
        """If the non-modal flat-pattern dialog is open for the current contour flange, regenerate it."""
        dlg = self._contour_flat_dialog
        if dlg is None or not dlg.isVisible():
            return
        if isinstance(self.current_feature, ContourFlangeFeature):
            dlg.update_feature(self.current_feature)

    def _parse_value(self, text: str):
        text = text.strip()
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return text

    def _apply(self) -> None:
        feat = self.current_feature
        if feat is None or self.history is None:
            return
        if isinstance(feat, dict) and feat.get("type") == "sketch":
            new_name = self.name_edit.text().strip() or "Sketch"
            for f in self.history.features:
                if f.get("type") == "sketch" and f.get("sketch_id") == feat.get("sketch_id"):
                    f["name"] = new_name
                    feat["name"] = new_name
                    break
            try:
                self.history.validate()
            except Exception:
                pass
            self.properties_changed.emit()
            return

        new_name = self.name_edit.text().strip()
        if new_name:
            feat.name = new_name
        dist_text = self.distance_edit.text().strip()
        parsed = self._parse_value(dist_text) if dist_text else None

        if isinstance(feat, ExtrudeFeature) and parsed is not None:
            feat.distance = parsed
            off = self._parse_value(self.offset_edit.text())
            if off is not None:
                feat.start_offset = off
        elif isinstance(feat, RevolveFeature) and parsed is not None:
            feat.angle = parsed
        elif isinstance(feat, HoleFeature) and parsed is not None:
            if hasattr(feat, "diameter"):
                feat.diameter = parsed
            elif hasattr(feat, "radius"):
                feat.radius = parsed
            off = self._parse_value(self.offset_edit.text())
            if off is not None and hasattr(feat, "depth"):
                feat.depth = off
            dir_text = self.direction_edit.text().strip()
            if dir_text:
                try:
                    parts = [float(x) for x in dir_text.split(",")]
                    if len(parts) == 3:
                        feat.direction = parts
                except ValueError:
                    pass
        elif isinstance(feat, FilletFeature) and parsed is not None:
            feat.radius = parsed
            sel = self.selection_edit.text().strip()
            if sel:
                try:
                    feat.edges = [int(x.strip()) for x in sel.split(",") if x.strip()]
                except ValueError:
                    pass
        elif isinstance(feat, ChamferFeature) and parsed is not None:
            feat.distance = parsed
            feat.mode = self.mode_combo.currentText()
            off = self._parse_value(self.offset_edit.text())
            if off is not None:
                feat.distance2 = off
            sel = self.selection_edit.text().strip()
            if sel:
                try:
                    feat.edges = [int(x.strip()) for x in sel.split(",") if x.strip()]
                except ValueError:
                    pass
        elif isinstance(feat, ShellFeature) and parsed is not None:
            feat.thickness = parsed
            d = self.direction_edit.text().strip()
            if d in ("inside", "outside", "both"):
                feat.direction = d
        elif isinstance(feat, SweepFeature) and parsed is not None:
            feat.distance = parsed
            twist = self._parse_value(self.offset_edit.text())
            if twist is not None:
                feat.twist = twist
            pt = self.direction_edit.text().strip()
            if pt in ("polyline", "arc", "spline"):
                feat.path_type = pt
        elif isinstance(feat, LoftFeature):
            secs = self._parse_value(self.distance_edit.text())
            if secs is not None:
                try:
                    feat.sections = max(1, int(secs))
                except (TypeError, ValueError):
                    pass
            resamp = self._parse_value(self.offset_edit.text())
            if resamp is not None:
                try:
                    feat.resample_count = max(0, int(resamp))
                except (TypeError, ValueError):
                    pass
            ids = self.sketch_label.text().strip()
            if ids:
                feat.sketch_ids = [s.strip() for s in ids.split(",") if s.strip()]
        elif isinstance(feat, PatternFeature):
            cnt = self._parse_value(self.distance_edit.text())
            if cnt is not None:
                feat.count = cnt
            sp = self._parse_value(self.offset_edit.text())
            if sp is not None:
                feat.spacing = sp
            pt = self.direction_edit.text().strip()
            if pt in ("linear", "circular", "rectangular", "path"):
                feat.pattern_type = pt
        elif isinstance(feat, BaseFlangeFeature):
            thick = self._parse_value(self.distance_edit.text())
            if thick is not None:
                feat.thickness = thick
            rule = self.direction_edit.text().strip()
            if rule:
                feat.rule_name = rule
        elif isinstance(feat, (EdgeFlangeFeature, ContourFlangeFeature)):
            dist = self._parse_value(self.distance_edit.text())
            if dist is not None:
                feat.distance = dist
            ang = self._parse_value(self.offset_edit.text())
            if ang is not None:
                feat.angle_deg = ang
            rule = self.direction_edit.text().strip()
            if rule:
                feat.rule_name = rule

        new_dict = feat.to_dict()
        for i, f in enumerate(self.history.features):
            if f.get("id") == feat.id:
                self.history.features[i] = new_dict
                break
        try:
            self.history.validate()
        except Exception:
            pass
        self.properties_changed.emit()
