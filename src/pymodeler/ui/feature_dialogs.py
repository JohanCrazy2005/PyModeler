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

class SweepDialog(QDialog):
    def __init__(self, sketch_ids=None, parent=None):
        super().__init__(parent); self.setWindowTitle("Sweep")
        layout = QVBoxLayout(self); form = QFormLayout()
        self.sketch_combo = QComboBox()
        for sid in (sketch_ids or []): self.sketch_combo.addItem(sid)
        form.addRow("Sketch:", self.sketch_combo)
        self.distance_spin = QDoubleSpinBox(); self.distance_spin.setRange(0.001, 1e6); self.distance_spin.setValue(10.0); form.addRow("Distance:", self.distance_spin)
        self.twist_spin = QDoubleSpinBox(); self.twist_spin.setRange(-3600, 3600); form.addRow("Twist (°):", self.twist_spin)
        self.path_type_combo = QComboBox(); self.path_type_combo.addItems(["polyline", "spline", "arc"]); self.path_type_combo.currentTextChanged.connect(self._on_path_type); form.addRow("Path type:", self.path_type_combo)
        self.path_points_edit = QLineEdit(); self.path_points_edit.textChanged.connect(self._sync_list_from_text); form.addRow("Path points:", self.path_points_edit)
        self.spline_segments_spin = QSpinBox(); self.spline_segments_spin.setRange(4, 256); self.spline_segments_spin.setValue(32); form.addRow("Spline segments:", self.spline_segments_spin)
        self.closed_check = QCheckBox("Closed path"); form.addRow("", self.closed_check)
        self.operation_combo = QComboBox(); self.operation_combo.addItems(["new", "join", "cut", "intersect"]); form.addRow("Operation:", self.operation_combo)
        self.arc_center_x = QDoubleSpinBox(); self.arc_center_y = QDoubleSpinBox(); self.arc_center_z = QDoubleSpinBox()
        for s in (self.arc_center_x, self.arc_center_y, self.arc_center_z): s.setRange(-1e6, 1e6)
        row = QHBoxLayout(); row.addWidget(self.arc_center_x); row.addWidget(self.arc_center_y); row.addWidget(self.arc_center_z); form.addRow("Arc center:", row)
        self.arc_radius_spin = QDoubleSpinBox(); self.arc_radius_spin.setRange(0.001, 1e6); self.arc_radius_spin.setValue(10.0); form.addRow("Arc radius:", self.arc_radius_spin)
        self.arc_start_spin = QDoubleSpinBox(); self.arc_start_spin.setRange(-3600, 3600); form.addRow("Arc start °:", self.arc_start_spin)
        self.arc_sweep_spin = QDoubleSpinBox(); self.arc_sweep_spin.setRange(-3600, 3600); self.arc_sweep_spin.setValue(90.0); form.addRow("Arc sweep °:", self.arc_sweep_spin)
        self.arc_axis_x = QDoubleSpinBox(); self.arc_axis_y = QDoubleSpinBox(); self.arc_axis_z = QDoubleSpinBox(); self.arc_axis_z.setValue(1.0)
        for s in (self.arc_axis_x, self.arc_axis_y, self.arc_axis_z): s.setRange(-1e3, 1e3)
        row2 = QHBoxLayout(); row2.addWidget(self.arc_axis_x); row2.addWidget(self.arc_axis_y); row2.addWidget(self.arc_axis_z); form.addRow("Arc axis:", row2)
        self.arc_segments_spin = QSpinBox(); self.arc_segments_spin.setRange(4, 256); self.arc_segments_spin.setValue(16); form.addRow("Arc segments:", self.arc_segments_spin)
        layout.addLayout(form)
        self.points_list = QListWidget(); layout.addWidget(self.points_list)
        self.points_status = QLabel("0 points"); layout.addWidget(self.points_status)
        add_row = QHBoxLayout()
        self.new_pt_x = QDoubleSpinBox(); self.new_pt_y = QDoubleSpinBox(); self.new_pt_z = QDoubleSpinBox()
        for s in (self.new_pt_x, self.new_pt_y, self.new_pt_z): s.setRange(-1e6, 1e6)
        add_row.addWidget(self.new_pt_x); add_row.addWidget(self.new_pt_y); add_row.addWidget(self.new_pt_z)
        self.add_point_btn = QPushButton("Add"); self.add_point_btn.clicked.connect(self._add_point); add_row.addWidget(self.add_point_btn); layout.addLayout(add_row)
        btn_row = QHBoxLayout()
        rem = QPushButton("Remove selected"); rem.clicked.connect(self._remove_selected_point); btn_row.addWidget(rem)
        clr = QPushButton("Clear"); clr.clicked.connect(self._clear_points); btn_row.addWidget(clr); layout.addLayout(btn_row)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
        self.resize(420, 560); self.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True); self.show()
        self._on_path_type(self.path_type_combo.currentText())
    def _on_path_type(self, text):
        is_arc = text == "arc"; is_spline = text == "spline"; is_poly = text == "polyline"
        self.path_points_edit.setVisible(not is_arc); self.spline_segments_spin.setVisible(is_spline)
        self.closed_check.setVisible(is_poly or is_spline); self.points_list.setVisible(not is_arc); self.add_point_btn.setVisible(not is_arc)
        for w in (self.arc_radius_spin, self.arc_start_spin, self.arc_sweep_spin, self.arc_segments_spin, self.arc_center_x, self.arc_center_y, self.arc_center_z, self.arc_axis_x, self.arc_axis_y, self.arc_axis_z):
            w.setVisible(is_arc)
    def _points_from_list(self):
        pts = []
        for i in range(self.points_list.count()):
            parts = [p.strip() for p in self.points_list.item(i).text().replace(",", " ").split()]
            if len(parts) >= 3:
                try: pts.append([float(parts[0]), float(parts[1]), float(parts[2])])
                except ValueError: pass
        return pts
    def _update_status(self):
        n = self.points_list.count(); self.points_status.setText(f"{n} point" if n == 1 else f"{n} points")
    def _sync_text_from_list(self):
        pts = self._points_from_list()
        self.path_points_edit.blockSignals(True); self.path_points_edit.setText("; ".join(f"{p[0]},{p[1]},{p[2]}" for p in pts)); self.path_points_edit.blockSignals(False); self._update_status()
    def _sync_list_from_text(self):
        pts = _parse_points(self.path_points_edit.text())
        self.points_list.blockSignals(True); self.points_list.clear()
        for p in pts: self.points_list.addItem(f"{p[0]},{p[1]},{p[2]}")
        self.points_list.blockSignals(False); self._update_status()
    def _add_point(self):
        self.points_list.addItem(f"{self.new_pt_x.value()},{self.new_pt_y.value()},{self.new_pt_z.value()}"); self._sync_text_from_list()
    def _remove_selected_point(self):
        row = self.points_list.currentRow()
        if row >= 0: self.points_list.takeItem(row); self._sync_text_from_list()
    def _clear_points(self):
        self.points_list.clear(); self.path_points_edit.clear(); self._update_status()
    def get_values(self):
        path_type = self.path_type_combo.currentText()
        vals = {"sketch_id": self.sketch_combo.currentText(), "distance": float(self.distance_spin.value()), "twist": float(self.twist_spin.value()), "path_type": path_type, "operation": self.operation_combo.currentText(), "closed": self.closed_check.isChecked() if path_type in ("polyline", "spline") else False}
        if path_type == "arc":
            vals.update({"path_points": None, "arc_center": [float(self.arc_center_x.value()), float(self.arc_center_y.value()), float(self.arc_center_z.value())], "arc_radius": float(self.arc_radius_spin.value()), "arc_start_angle": float(self.arc_start_spin.value()), "arc_sweep_angle": float(self.arc_sweep_spin.value()), "arc_axis": [float(self.arc_axis_x.value()), float(self.arc_axis_y.value()), float(self.arc_axis_z.value())], "arc_segments": int(self.arc_segments_spin.value())})
        else:
            vals["path_points"] = _parse_points(self.path_points_edit.text())
            if path_type == "spline": vals["spline_segments"] = int(self.spline_segments_spin.value())
        return vals

class LoftDialog(QDialog):
    def __init__(self, sketch_ids=None, parent=None):
        super().__init__(parent); self.setWindowTitle("Loft"); self._sketch_ids = list(sketch_ids or [])
        layout = QVBoxLayout(self); form = QFormLayout()
        self.sections_spin = QSpinBox(); self.sections_spin.setRange(1, 64); self.sections_spin.setValue(1); form.addRow("Sections:", self.sections_spin)
        self.offset_spin = QSpinBox(); self.offset_spin.setRange(0, 64); form.addRow("Start offset:", self.offset_spin)
        self.guide_rails_edit = QLineEdit(); form.addRow("Guide rails:", self.guide_rails_edit)
        self.guide_closed_cb = QCheckBox("Guide closed"); form.addRow("", self.guide_closed_cb)
        self.ruled_cb = QCheckBox("Ruled"); form.addRow("", self.ruled_cb)
        self.resample_combo = QComboBox(); self.resample_combo.addItems(["arc_length", "uniform"]); form.addRow("Resample:", self.resample_combo)
        self.start_cond_combo = QComboBox(); self.start_cond_combo.addItems(["free", "tangent", "curvature"]); form.addRow("Start condition:", self.start_cond_combo)
        self.end_cond_combo = QComboBox(); self.end_cond_combo.addItems(["free", "tangent", "curvature"]); form.addRow("End condition:", self.end_cond_combo)
        self.operation_combo = QComboBox(); self.operation_combo.addItems(["new", "join", "cut", "intersect"]); form.addRow("Operation:", self.operation_combo)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
    def get_values(self):
        return {"sections": int(self.sections_spin.value()), "start_offset": int(self.offset_spin.value()), "guide_rails": _parse_guide_rails(self.guide_rails_edit.text()), "guide_closed": self.guide_closed_cb.isChecked(), "ruled": self.ruled_cb.isChecked(), "resample_method": self.resample_combo.currentText(), "start_condition": self.start_cond_combo.currentText(), "end_condition": self.end_cond_combo.currentText(), "operation": self.operation_combo.currentText(), "sketch_ids": list(self._sketch_ids)}

class PatternDialog(QDialog):
    def __init__(self, feature_ids=None, parent=None):
        super().__init__(parent); self.setWindowTitle("Pattern"); self._feature_ids = list(feature_ids or [])
        layout = QVBoxLayout(self); form = QFormLayout()
        self.source_combo = QComboBox()
        for fid in self._feature_ids: self.source_combo.addItem(fid)
        form.addRow("Source feature:", self.source_combo)
        self.type_combo = QComboBox(); self.type_combo.addItems(["linear", "circular"]); form.addRow("Type:", self.type_combo)
        self.count_spin = QSpinBox(); self.count_spin.setRange(2, 256); self.count_spin.setValue(2); form.addRow("Count:", self.count_spin)
        self.angle_spin = QDoubleSpinBox(); self.angle_spin.setRange(-3600, 3600); self.angle_spin.setValue(360.0); form.addRow("Angle (°):", self.angle_spin)
        self.spacing_spin = QDoubleSpinBox(); self.spacing_spin.setRange(0.001, 1e6); self.spacing_spin.setValue(10.0); form.addRow("Spacing:", self.spacing_spin)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
    def get_values(self):
        return {"source_feature_id": self.source_combo.currentText() or (self._feature_ids[0] if self._feature_ids else ""), "pattern_type": self.type_combo.currentText(), "count": int(self.count_spin.value()), "angle": float(self.angle_spin.value()), "spacing": float(self.spacing_spin.value())}

class RevolveDialog(QDialog):
    def __init__(self, sketch_ids=None, parent=None):
        super().__init__(parent); self.setWindowTitle("Revolve")
        layout = QVBoxLayout(self); form = QFormLayout()
        self.sketch_combo = QComboBox()
        for sid in (sketch_ids or []): self.sketch_combo.addItem(sid)
        form.addRow("Sketch:", self.sketch_combo)
        self.angle_spin = QDoubleSpinBox(); self.angle_spin.setRange(0.1, 360); self.angle_spin.setValue(360); form.addRow("Angle (°):", self.angle_spin)
        self.segments_spin = QSpinBox(); self.segments_spin.setRange(4, 256); self.segments_spin.setValue(16); form.addRow("Segments:", self.segments_spin)
        self.symmetric_check = QCheckBox("Symmetric"); form.addRow("", self.symmetric_check)
        self.operation_combo = QComboBox(); self.operation_combo.addItems(["new", "join", "cut", "intersect"]); form.addRow("Operation:", self.operation_combo)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
    def get_values(self):
        return {"sketch_id": self.sketch_combo.currentText(), "angle": float(self.angle_spin.value()), "segments": int(self.segments_spin.value()), "symmetric": self.symmetric_check.isChecked(), "operation": self.operation_combo.currentText()}

class HoleDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle("Hole")
        layout = QVBoxLayout(self); form = QFormLayout()
        self.diameter_spin = QDoubleSpinBox(); self.diameter_spin.setRange(0.001, 1e6); self.diameter_spin.setValue(5.0); form.addRow("Diameter:", self.diameter_spin)
        self.depth_spin = QDoubleSpinBox(); self.depth_spin.setRange(0.001, 1e6); self.depth_spin.setValue(10.0); form.addRow("Depth:", self.depth_spin)
        self.extent_combo = QComboBox(); self.extent_combo.addItems(["blind", "through_all"]); form.addRow("Extent:", self.extent_combo)
        self.operation_combo = QComboBox(); self.operation_combo.addItems(["cut", "new", "join"]); form.addRow("Operation:", self.operation_combo)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
    def get_values(self):
        return {"diameter": float(self.diameter_spin.value()), "depth": float(self.depth_spin.value()), "extent": self.extent_combo.currentText(), "operation": self.operation_combo.currentText()}

class FilletDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle("Fillet")
        layout = QVBoxLayout(self); form = QFormLayout()
        self.radius_spin = QDoubleSpinBox(); self.radius_spin.setRange(0.001, 1e6); self.radius_spin.setValue(1.0); form.addRow("Radius:", self.radius_spin)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
    def get_values(self): return {"radius": float(self.radius_spin.value())}

class ChamferDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle("Chamfer")
        layout = QVBoxLayout(self); form = QFormLayout()
        self.distance_spin = QDoubleSpinBox(); self.distance_spin.setRange(0.001, 1e6); self.distance_spin.setValue(1.0); form.addRow("Distance:", self.distance_spin)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
    def get_values(self): return {"distance": float(self.distance_spin.value())}

class ShellDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle("Shell")
        layout = QVBoxLayout(self); form = QFormLayout()
        self.thickness_spin = QDoubleSpinBox(); self.thickness_spin.setRange(0.001, 1e6); self.thickness_spin.setValue(1.0); form.addRow("Thickness:", self.thickness_spin)
        layout.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); layout.addWidget(bb)
    def get_values(self): return {"thickness": float(self.thickness_spin.value())}
