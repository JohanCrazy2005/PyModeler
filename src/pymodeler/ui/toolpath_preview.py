"""Toolpath preview widget and dialog.

Shows 2D toolpath paths parsed from G-code and exposes live controls
for strategy, feeds, spindle, coolant, helical entry, and origin offsets.
"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core.display_units import get_display_unit, to_display, from_display, unit_suffix
from pymodeler.core.toolpath import ToolpathJob, parse_gcode_paths

STRATEGIES = ["concentric", "zigzag", "spiral", "archimedean", "morph", "facing"]


class ToolpathPreviewWidget(QWidget):
    """Simple 2D preview of a ToolpathJob's G-code paths."""

    def __init__(self, job: Optional[ToolpathJob] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.job = job
        self.setMinimumSize(300, 200)
        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(self.backgroundRole(), QColor(30, 30, 34))
        self.setPalette(pal)

    def set_job(self, job: Optional[ToolpathJob]) -> None:
        self.job = job
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(30, 30, 34))

        if not self.job or not self.job.gcode:
            painter.setPen(QColor(140, 140, 140))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No toolpath")
            return

        segs = parse_gcode_paths(self.job.gcode)
        if not segs:
            painter.setPen(QColor(140, 140, 140))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Empty path")
            return

        xs = [p[0] for s in segs for p in s]
        ys = [p[1] for s in segs for p in s]
        if not xs:
            return
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        w = max(maxx - minx, 1e-3)
        h = max(maxy - miny, 1e-3)

        margin = 20
        avail_w = self.width() - 2 * margin
        avail_h = self.height() - 2 * margin
        scale = min(avail_w / w, avail_h / h)

        def to_screen(x: float, y: float) -> QPointF:
            sx = margin + (x - minx) * scale
            sy = self.height() - margin - (y - miny) * scale
            return QPointF(sx, sy)

        painter.setPen(QPen(QColor(180, 140, 60), 1, Qt.PenStyle.DashLine))
        ox = float(getattr(self.job, "origin_x", 0.0) or 0.0)
        oy = float(getattr(self.job, "origin_y", 0.0) or 0.0)
        ow, oh = self.job.width, self.job.height
        corners = [
            to_screen(ox, oy),
            to_screen(ox + ow, oy),
            to_screen(ox + ow, oy + oh),
            to_screen(ox, oy + oh),
        ]
        for i in range(4):
            painter.drawLine(corners[i], corners[(i + 1) % 4])

        painter.setPen(QPen(QColor(80, 200, 120), 2))
        for seg in segs:
            if len(seg) < 2:
                continue
            for i in range(len(seg) - 1):
                painter.drawLine(to_screen(*seg[i]), to_screen(*seg[i + 1]))


class ToolpathPreviewDialog(QDialog):
    """Dialog to preview and tweak a ToolpathJob."""

    def __init__(self, job: ToolpathJob, parent: Optional[QWidget] = None, viewport=None) -> None:
        super().__init__(parent)
        self.job = job
        self.viewport = viewport
        self.setWindowTitle(f"Toolpath Preview — {job.name}")
        self.resize(720, 520)

        root = QVBoxLayout(self)
        form = QFormLayout()

        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(STRATEGIES)
        idx = self.strategy_combo.findText(job.strategy)
        if idx >= 0:
            self.strategy_combo.setCurrentIndex(idx)
        self.strategy_combo.currentTextChanged.connect(self._on_strategy)
        form.addRow("Strategy:", self.strategy_combo)

        self.feed_spin = QDoubleSpinBox()
        self.feed_spin.setRange(1.0, 20000.0)
        self.feed_spin.setValue(job.feed)
        self.feed_spin.setSuffix(" mm/min")
        self.feed_spin.setToolTip("Cutting feed rate (base mm/min; displayed in preferred units)")
        self.feed_spin.valueChanged.connect(self._on_feed)
        form.addRow("Feed:", self.feed_spin)

        self.plunge_spin = QDoubleSpinBox()
        self.plunge_spin.setRange(1.0, 5000.0)
        self.plunge_spin.setValue(getattr(job, "plunge_feed", 150.0))
        self.plunge_spin.setSuffix(" mm/min")
        self.plunge_spin.setToolTip("Plunge feed rate (base mm/min; displayed in preferred units)")
        self.plunge_spin.valueChanged.connect(self._on_plunge)
        form.addRow("Plunge feed:", self.plunge_spin)

        self.spindle_spin = QSpinBox()
        self.spindle_spin.setRange(0, 60000)
        self.spindle_spin.setSingleStep(100)
        self.spindle_spin.setValue(int(getattr(job, "spindle_speed", 12000)))
        self.spindle_spin.setSuffix(" RPM")
        self.spindle_spin.setToolTip("Spindle speed (RPM). Stored as integer.")
        self.spindle_spin.valueChanged.connect(self._on_spindle)
        form.addRow("Spindle:", self.spindle_spin)

        self.tool_spin = QSpinBox()
        self.tool_spin.setRange(1, 99)
        self.tool_spin.setValue(int(getattr(job, "tool_number", 1)))
        self.tool_spin.valueChanged.connect(self._on_tool)
        form.addRow("Tool #:", self.tool_spin)

        self.coolant_combo = QComboBox()
        self.coolant_combo.addItems(["none", "flood", "mist"])
        coolant = str(getattr(job, "coolant", "none") or "none")
        idx = self.coolant_combo.findText(coolant)
        if idx >= 0:
            self.coolant_combo.setCurrentIndex(idx)
        self.coolant_combo.setToolTip("Coolant mode (none / flood=M08 / mist=M07). Ends with M09.")
        self.coolant_combo.currentTextChanged.connect(self._on_coolant)
        form.addRow("Coolant:", self.coolant_combo)

        self.coolant_dwell_spin = QDoubleSpinBox()
        self.coolant_dwell_spin.setRange(0.0, 60.0)
        self.coolant_dwell_spin.setSingleStep(0.5)
        self.coolant_dwell_spin.setDecimals(1)
        self.coolant_dwell_spin.setValue(float(getattr(job, "coolant_dwell", 0.0)))
        self.coolant_dwell_spin.setSuffix(" s")
        self.coolant_dwell_spin.setToolTip("Optional dwell after coolant on (G4 Pxxx seconds). 0 = no dwell.")
        self.coolant_dwell_spin.valueChanged.connect(self._on_coolant_dwell)
        form.addRow("Coolant dwell:", self.coolant_dwell_spin)

        self.origin_x_spin = QDoubleSpinBox()
        self.origin_x_spin.setRange(-10000.0, 10000.0)
        self.origin_x_spin.setDecimals(3)
        self.origin_x_spin.setSingleStep(1.0)
        self.origin_x_spin.setValue(float(getattr(job, "origin_x", 0.0) or 0.0))
        self.origin_x_spin.setSuffix(" mm")
        self.origin_x_spin.setToolTip("Origin X offset applied to all toolpath XY coordinates (base mm; display-unit aware)")
        self.origin_x_spin.valueChanged.connect(self._on_origin_x)
        form.addRow("Origin X:", self.origin_x_spin)

        self.origin_y_spin = QDoubleSpinBox()
        self.origin_y_spin.setRange(-10000.0, 10000.0)
        self.origin_y_spin.setDecimals(3)
        self.origin_y_spin.setSingleStep(1.0)
        self.origin_y_spin.setValue(float(getattr(job, "origin_y", 0.0) or 0.0))
        self.origin_y_spin.setSuffix(" mm")
        self.origin_y_spin.setToolTip("Origin Y offset applied to all toolpath XY coordinates (base mm; display-unit aware)")
        self.origin_y_spin.valueChanged.connect(self._on_origin_y)
        form.addRow("Origin Y:", self.origin_y_spin)

        self.safe_spin = QDoubleSpinBox()
        self.safe_spin.setRange(0.0, 200.0)
        self.safe_spin.setDecimals(2)
        self.safe_spin.setValue(getattr(job, "safe_z", 5.0))
        self.safe_spin.setSuffix(" mm")
        self.safe_spin.setToolTip("Safe Z retract height (base mm; displayed in preferred units)")
        self.safe_spin.valueChanged.connect(self._on_safe)
        form.addRow("Safe Z:", self.safe_spin)

        self.stepover_spin = QDoubleSpinBox()
        self.stepover_spin.setRange(0.1, 0.95)
        self.stepover_spin.setSingleStep(0.05)
        self.stepover_spin.setValue(job.stepover_fraction)
        self.stepover_spin.valueChanged.connect(self._on_stepover)
        form.addRow("Stepover:", self.stepover_spin)

        self.doc_spin = QDoubleSpinBox()
        self.doc_spin.setRange(0.1, 20.0)
        self.doc_spin.setValue(job.depth_of_cut)
        self.doc_spin.setSuffix(" mm")
        self.doc_spin.valueChanged.connect(self._on_doc)
        form.addRow("Depth of cut:", self.doc_spin)

        self.adaptive_check = QCheckBox("Adaptive stepover")
        self.adaptive_check.setChecked(bool(getattr(job, "adaptive_stepover", False)))
        self.adaptive_check.toggled.connect(self._on_adaptive)
        form.addRow(self.adaptive_check)

        self.helical_check = QCheckBox("Helical entry")
        self.helical_check.setChecked(bool(getattr(job, "helical_entry", False)))
        self.helical_check.toggled.connect(self._on_helical)
        form.addRow(self.helical_check)

        self.helix_radius_spin = QDoubleSpinBox()
        self.helix_radius_spin.setRange(0.0, 100.0)
        self.helix_radius_spin.setSingleStep(0.5)
        self.helix_radius_spin.setDecimals(3)
        self.helix_radius_spin.setValue(float(getattr(job, "helix_radius", 0.0)))
        self.helix_radius_spin.setSuffix(" mm")
        self.helix_radius_spin.valueChanged.connect(self._on_helix_radius)
        form.addRow("Helix radius:", self.helix_radius_spin)

        self.helix_pitch_spin = QDoubleSpinBox()
        self.helix_pitch_spin.setRange(0.0, 50.0)
        self.helix_pitch_spin.setSingleStep(0.25)
        self.helix_pitch_spin.setDecimals(3)
        self.helix_pitch_spin.setValue(float(getattr(job, "helix_pitch", 0.0)))
        self.helix_pitch_spin.setSuffix(" mm")
        self.helix_pitch_spin.valueChanged.connect(self._on_helix_pitch)
        form.addRow("Helix pitch:", self.helix_pitch_spin)

        self.lead_arc_combo = QComboBox()
        self.lead_arc_combo.addItems(["G02", "G03"])
        lead = str(getattr(job, "lead_arc_cmd", "G03") or "G03")
        idx = self.lead_arc_combo.findText(lead)
        if idx >= 0:
            self.lead_arc_combo.setCurrentIndex(idx)
        self.lead_arc_combo.currentTextChanged.connect(self._on_lead_arc)
        form.addRow("Lead arc:", self.lead_arc_combo)

        unit = get_display_unit()
        suffix = unit_suffix(unit)
        feed_suffix = " in/min" if unit == "in" else " mm/min"
        self.doc_spin.setValue(to_display(job.depth_of_cut, unit))
        self.doc_spin.setDecimals(3 if unit == "in" else 2)
        self.doc_spin.setSuffix(suffix)
        self.helix_radius_spin.setValue(to_display(float(getattr(job, "helix_radius", 0.0)), unit))
        self.helix_radius_spin.setSuffix(suffix)
        self.helix_pitch_spin.setValue(to_display(float(getattr(job, "helix_pitch", 0.0)), unit))
        self.helix_pitch_spin.setSuffix(suffix)
        self.feed_spin.setValue(to_display(job.feed, unit))
        self.feed_spin.setDecimals(2 if unit == "in" else 0)
        self.feed_spin.setSuffix(feed_suffix)
        self.plunge_spin.setValue(to_display(getattr(job, "plunge_feed", 150.0), unit))
        self.plunge_spin.setDecimals(2 if unit == "in" else 0)
        self.plunge_spin.setSuffix(feed_suffix)
        self.safe_spin.setValue(to_display(getattr(job, "safe_z", 5.0), unit))
        self.safe_spin.setDecimals(3 if unit == "in" else 2)
        self.safe_spin.setSuffix(suffix)
        self.origin_x_spin.setValue(to_display(float(getattr(job, "origin_x", 0.0) or 0.0), unit))
        self.origin_x_spin.setDecimals(3 if unit == "in" else 2)
        self.origin_x_spin.setSuffix(suffix)
        self.origin_y_spin.setValue(to_display(float(getattr(job, "origin_y", 0.0) or 0.0), unit))
        self.origin_y_spin.setDecimals(3 if unit == "in" else 2)
        self.origin_y_spin.setSuffix(suffix)

        root.addLayout(form)

        self.preview = ToolpathPreviewWidget(job, self)
        root.addWidget(self.preview, stretch=1)

        self.length_label = QLabel("Length: —")
        root.addWidget(self.length_label)

        btns = QHBoxLayout()
        export_btn = QPushButton("Export G-code…")
        export_btn.clicked.connect(self._export_gcode)
        btns.addWidget(export_btn)
        push_btn = QPushButton("Push to viewport")
        push_btn.clicked.connect(self._push_to_viewport)
        btns.addWidget(push_btn)
        clear_btn = QPushButton("Clear overlay")
        clear_btn.clicked.connect(self._clear_from_viewport)
        btns.addWidget(clear_btn)
        btns.addStretch()
        root.addLayout(btns)

        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        box.rejected.connect(self.reject)
        box.accepted.connect(self.accept)
        root.addWidget(box)

        self._regenerate()

    def _regenerate(self) -> None:
        self.job.generate()
        unit = get_display_unit()
        length_disp = to_display(self.job.estimated_length, unit)
        self.length_label.setText(f"{length_disp:.2f}{unit_suffix(unit)}")
        self.preview.set_job(self.job)
        self.preview.update()

    def _on_strategy(self, text: str) -> None:
        self.job.strategy = text
        self._regenerate()

    def _on_feed(self, value: float) -> None:
        self.job.feed = from_display(value)
        self._regenerate()

    def _on_plunge(self, value: float) -> None:
        self.job.plunge_feed = from_display(value)
        self._regenerate()

    def _on_spindle(self, value: int) -> None:
        self.job.spindle_speed = int(value)
        self._regenerate()

    def _on_tool(self, value: int) -> None:
        self.job.tool_number = int(value)
        self._regenerate()

    def _on_coolant(self, text: str) -> None:
        self.job.coolant = text
        self._regenerate()

    def _on_coolant_dwell(self, value: float) -> None:
        self.job.coolant_dwell = float(value)
        self._regenerate()

    def _on_origin_x(self, value: float) -> None:
        self.job.origin_x = from_display(value)
        self._regenerate()

    def _on_origin_y(self, value: float) -> None:
        self.job.origin_y = from_display(value)
        self._regenerate()

    def _on_safe(self, value: float) -> None:
        self.job.safe_z = from_display(value)
        self._regenerate()

    def _on_stepover(self, value: float) -> None:
        self.job.stepover_fraction = value
        self._regenerate()

    def _on_doc(self, value: float) -> None:
        self.job.depth_of_cut = from_display(value)
        self._regenerate()

    def _on_adaptive(self, checked: bool) -> None:
        self.job.adaptive_stepover = checked
        self._regenerate()

    def _on_helical(self, checked: bool) -> None:
        self.job.helical_entry = checked
        self._regenerate()

    def _on_helix_radius(self, value: float) -> None:
        self.job.helix_radius = from_display(value)
        self._regenerate()

    def _on_helix_pitch(self, value: float) -> None:
        self.job.helix_pitch = from_display(value)
        self._regenerate()

    def _on_lead_arc(self, text: str) -> None:
        self.job.lead_arc_cmd = text
        self._regenerate()

    def _push_to_viewport(self) -> None:
        if not self.viewport or not self.job.gcode:
            return
        segs = parse_gcode_paths(self.job.gcode)
        self.viewport.set_toolpath_overlay(segs, z=-self.job.depth / 2.0)

    def _clear_from_viewport(self) -> None:
        if self.viewport:
            self.viewport.clear_toolpath_overlay()

    def _export_gcode(self) -> None:
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        path, _ = QFileDialog.getSaveFileName(
            self, "Export G-code", f"{self.job.name}.nc", "G-code (*.nc *.gcode);;All (*)"
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.job.gcode or "")
                QMessageBox.information(self, "Exported", f"Wrote {path}")
            except OSError as exc:
                QMessageBox.warning(self, "Export failed", str(exc))


def show_toolpath_preview(
    job: ToolpathJob,
    parent: Optional[QWidget] = None,
    viewport=None,
) -> ToolpathPreviewDialog:
    """Convenience launcher used by MainWindow."""
    dlg = ToolpathPreviewDialog(job, parent=parent, viewport=viewport)
    dlg.show()
    return dlg
