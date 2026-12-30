"""Feature creation dialogs for PyModeler."""
from __future__ import annotations
from typing import List, Optional, Sequence
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton,
    QSpinBox, QVBoxLayout,
)

def _parse_points(text: str) -> List[List[float]]:
    pts = []
    for chunk in (text or "").split(";"):
        parts = [p.strip() for p in chunk.replace(",", " ").split()]
        if len(parts) >= 3:
            try: pts.append([float(parts[0]), float(parts[1]), float(parts[2])])
            except ValueError: pass
        elif len(parts) == 2:
            try: pts.append([float(parts[0]), float(parts[1]), 0.0])
            except ValueError: pass
    return pts

def _parse_guide_rails(text: str) -> List[List[List[float]]]:
    return [p for rail in (text or "").split("|") if (p := _parse_points(rail))]

class ExtrudeDialog(QDialog):
    def __init__(self, sketch_ids=None, parent=None, *, default_distance=10.0):
        super().__init__(parent)
        self.setWindowTitle("Extrude")
        layout = QVBoxLayout(self); form = QFormLayout()
        self.sketch_combo = QComboBox()
        for sid in (sketch_ids or []): self.sketch_combo.addItem(sid)
        if not sketch_ids: self.sketch_combo.addItem("(none)")
        form.addRow("Sketch:", self.sketch_combo)
        self.distance_spin = QDoubleSpinBox(); self.distance_spin.setRange(0.001, 1e6); self.distance_spin.setDecimals(3); self.distance_spin.setValue(float(default_distance)); form.addRow("Distance:", self.distance_spin)
        self.offset_spin = QDoubleSpinBox(); self.offset_spin.setRange(-1e6, 1e6); self.offset_spin.setDecimals(3); form.addRow("Start offset:", self.offset_spin)
        self.symmetric_check = QCheckBox("Symmetric"); form.addRow("", self.symmetric_check)
        self.operation_combo = QComboBox(); self.operation_combo.addItems(["new", "join", "cut", "intersect"]); form.addRow("Operation:", self.operation_combo)
        self.axis_combo = QComboBox(); self.axis_combo.addItems(["Average Normal", "Z Axis", "Y Axis", "X Axis"]); form.addRow("Direction:", self.axis_combo)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
        self.resize(360, 280); self.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True); self.show()
    def get_distance(self): return float(self.distance_spin.value())
    def get_direction(self):
        t = self.axis_combo.currentText()
        return {"X Axis": [1.0,0.0,0.0], "Y Axis": [0.0,1.0,0.0], "Z Axis": [0.0,0.0,1.0]}.get(t)
    def get_values(self):
        d = self.get_direction() or [0.0, 0.0, 1.0]
        sid = self.sketch_combo.currentText()
        return {"sketch_id": "" if sid == "(none)" else sid, "distance": float(self.distance_spin.value()), "start_offset": float(self.offset_spin.value()), "symmetric": self.symmetric_check.isChecked(), "operation": self.operation_combo.currentText(), "direction": d}
