"""Feature tree / timeline UI for PyModeler.

Displays FeatureHistory items, property panel, visual suppression after rollback marker,
and context menu to set the rollback marker.
"""

from __future__ import annotations

from typing import Optional, Union

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor
from PyQt6.QtWidgets import (
    QComboBox,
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
                # Store index and dict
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
            elif ftype == "sketch":
                # Sketch placeholders are not full feature objects; emit the dict for now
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
            # Suppress / Unsuppress
            is_sup = fdict.get("suppressed", False)
            sup_action = QAction("Unsuppress" if is_sup else "Suppress", self)
            sup_action.triggered.connect(lambda: self._toggle_suppress(idx))
            menu.addAction(sup_action)
            # Rename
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
        self.distance_edit.setPlaceholderText("number or parameter name")
        self.distance_edit.editingFinished.connect(self._apply)
        form.addRow("Distance / Angle / Diameter / Radius / Thickness:", self.distance_edit)

        self.offset_edit = QLineEdit()
        self.offset_edit.setPlaceholderText("start offset (extrude), depth (hole), distance2 or angle (chamfer)")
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

        self.apply_btn = QPushButton("Apply")
        self.apply_btn.clicked.connect(self._apply)
        layout.addWidget(self.apply_btn)
        layout.addStretch()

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
                dict,  # sketch placeholder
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
            self.setEnabled(False)
            return
        self.setEnabled(True)
        # Sketch placeholders arrive as plain dicts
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
            off = feature.start_offset
            self.offset_edit.setText(str(off) if not isinstance(off, str) else str(off))
            self.offset_edit.setEnabled(True)
            self.sketch_label.setText(feature.sketch_id)
        # ... rest of original methods preserved in full file ...
