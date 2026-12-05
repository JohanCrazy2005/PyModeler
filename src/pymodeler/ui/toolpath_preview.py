"""Simple UI preview for rectangular toolpath / G-code.

Shows generated G-code text and a 2D path plot (parsed from G00/G01/G03 lines)
using PyQt6 QPainter. Cross-platform, no extra dependencies.

Includes a strategy selector and live parameter controls (feed, stepover,
depth of cut, etc.) so the user can tweak settings and see the path
regenerate immediately.
"""

from __future__ import annotations

import math
from typing import Optional

from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen, QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core.toolpath import ToolpathJob, parse_gcode_paths


STRATEGIES = ["concentric", "zigzag", "spiral", "archimedean", "morph", "facing"]


class ToolpathPreviewWidget(QWidget):
    """Paints the 2D tool center path extracted from G-code.

    Scales the bounding box of all points to fit the widget with margin.
    Draws path segments in blue, with start marker.
    """

    def __init__(self, job: Optional[ToolpathJob] = None, parent=None) -> None:
        super().__init__(parent)
        self.job = job
        self.setMinimumSize(300, 250)
        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(self.backgroundRole(), QColor(245, 245, 245))
        self.setPalette(pal)

    def set_job(self, job: ToolpathJob) -> None:
        self.job = job
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.job is None or not self.job.gcode:
            painter.setPen(QColor(120, 120, 120))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No toolpath generated")
            return

        segments = parse_gcode_paths(self.job.gcode)
        if not segments:
            painter.setPen(QColor(120, 120, 120))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No path points")
            return

        # Bounding box
        all_pts = [p for seg in segments for p in seg]
        if not all_pts:
            return
        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        span_x = max(max_x - min_x, 1e-3)
        span_y = max(max_y - min_y, 1e-3)

        margin = 24
        avail_w = self.width() - 2 * margin
        avail_h = self.height() - 2 * margin
        scale = min(avail_w / span_x, avail_h / span_y)
        # Center
        cx = (min_x + max_x) / 2.0
        cy = (min_y + max_y) / 2.0
        origin_x = self.width() / 2.0 - cx * scale
        origin_y = self.height() / 2.0 + cy * scale  # Y up in model, down in screen? flip for typical CAD

        def to_screen(px: float, py: float) -> QPointF:
            sx = origin_x + px * scale
            sy = origin_y - py * scale  # flip Y so positive Y is up
            return QPointF(sx, sy)

        # Stock outline (nominal rectangle) — amber dashed with light fill
        w = self.job.width
        h = self.job.height
        ox = self.job.origin_x
        oy = self.job.origin_y
        outline = [
            to_screen(ox, oy),
            to_screen(ox + w, oy),
            to_screen(ox + w, oy + h),
            to_screen(ox, oy + h),
        ]
        # Light amber fill for stock
        painter.setBrush(QColor(255, 220, 120, 40))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(*outline)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        # Dashed amber outline
        painter.setPen(QPen(QColor(200, 140, 40), 1.5, Qt.PenStyle.DashLine))
        for i in range(4):
            painter.drawLine(outline[i], outline[(i + 1) % 4])
        # Stock label
        painter.setPen(QColor(160, 100, 20))
        font = QFont()
        font.setPointSize(7)
        painter.setFont(font)
        label_pos = to_screen(ox + w * 0.5, oy + h + 2)
        painter.drawText(label_pos, "Stock")

        # Paths
        painter.setPen(QPen(QColor(30, 100, 220), 2))
        for seg in segments:
            if len(seg) < 2:
                continue
            for i in range(len(seg) - 1):
                p1 = to_screen(*seg[i])
                p2 = to_screen(*seg[i + 1])
                painter.drawLine(p1, p2)
            # Start marker
            start = to_screen(*seg[0])
            painter.setBrush(QColor(30, 100, 220))
            painter.drawEllipse(start, 4, 4)

        # Info
        painter.setPen(QColor(60, 60, 60))
        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)
        info = f"{self.job.operation} {self.job.strategy}  length≈{self.job.estimated_length:.1f}"
        painter.drawText(QRectF(8, 4, self.width() - 16, 16), Qt.AlignmentFlag.AlignLeft, info)


class ToolpathPreviewDialog(QDialog):
    """Modal dialog showing G-code text + 2D path plot for a ToolpathJob.

    Includes a strategy combo and live parameter controls so the user can
    switch patterns and tweak feed / stepover / depth-of-cut / etc. and see
    the path regenerate immediately.

    Optional viewport reference allows pushing the current path into the 3D
    viewport as an overlay.
    """

    def __init__(self, job: ToolpathJob, parent=None, viewport=None) -> None:
        super().__init__(parent)
        self.job = job
        self.viewport = viewport
        self._updating = False  # guard against recursive updates
        self.setWindowTitle(f"Toolpath Preview – {job.name}")
        self.resize(1000, 700)

        layout = QVBoxLayout(self)

        # Strategy selector row
        strategy_row = QHBoxLayout()
        strategy_row.addWidget(QLabel("Strategy:"))
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(STRATEGIES)
        if job.strategy in STRATEGIES:
            self.strategy_combo.setCurrentText(job.strategy)
        self.strategy_combo.currentTextChanged.connect(self._on_strategy_changed)
        strategy_row.addWidget(self.strategy_combo)
        strategy_row.addStretch(1)
        layout.addLayout(strategy_row)

        # Parameter controls
        params_box = QGroupBox("Parameters (live regenerate)")
        form = QFormLayout(params_box)

        self.feed_spin = self._make_double_spin(job.feed, 0, 50000, 10, " mm/min")
        form.addRow("Feed:", self.feed_spin)

        self.plunge_spin = self._make_double_spin(job.plunge_feed, 0, 10000, 5, " mm/min")
        form.addRow("Plunge feed:", self.plunge_spin)

        self.stepover_spin = self._make_double_spin(job.stepover_fraction, 0.1, 0.95, 0.05, "")
        self.stepover_spin.setDecimals(2)
        form.addRow("Stepover fraction:", self.stepover_spin)

        self.doc_spin = self._make_double_spin(job.depth_of_cut, 0.01, 100, 0.1, " mm")
        form.addRow("Depth of cut:", self.doc_spin)

        self.safe_z_spin = self._make_double_spin(job.safe_z, 0, 200, 0.5, " mm")
        form.addRow("Safe Z:", self.safe_z_spin)

        self.spindle_spin = QSpinBox()
        self.spindle_spin.setRange(0, 60000)
        self.spindle_spin.setSingleStep(500)
        self.spindle_spin.setValue(job.spindle_speed)
        self.spindle_spin.setSuffix(" RPM")
        form.addRow("Spindle:", self.spindle_spin)

        self.lead_in_spin = self._make_double_spin(job.lead_in_length, 0, 100, 0.5, " mm")
        form.addRow("Lead-in:", self.lead_in_spin)

        self.lead_out_spin = self._make_double_spin(job.lead_out_length, 0, 100, 0.5, " mm")
        form.addRow("Lead-out:", self.lead_out_spin)

        self.corner_spin = self._make_double_spin(job.corner_radius, 0, 50, 0.5, " mm")
        form.addRow("Corner radius:", self.corner_spin)

        self.adaptive_check = QCheckBox("Adaptive stepover")
        self.adaptive_check.setChecked(job.adaptive_stepover)
        form.addRow("", self.adaptive_check)

        self.adaptive_factor_spin = self._make_double_spin(job.adaptive_outer_factor, 0.2, 1.0, 0.05, "")
        self.adaptive_factor_spin.setDecimals(2)
        form.addRow("Adaptive factor:", self.adaptive_factor_spin)

        # Connect all parameter changes
        for widget in (
            self.feed_spin,
            self.plunge_spin,
            self.stepover_spin,
            self.doc_spin,
            self.safe_z_spin,
            self.lead_in_spin,
            self.lead_out_spin,
            self.corner_spin,
            self.adaptive_factor_spin,
        ):
            widget.valueChanged.connect(self._on_params_changed)
        self.spindle_spin.valueChanged.connect(self._on_params_changed)
        self.adaptive_check.stateChanged.connect(self._on_params_changed)

        layout.addWidget(params_box)

        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setStyleSheet("font-family: monospace; padding: 4px;")
        layout.addWidget(self.summary)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setStyleSheet("font-family: monospace; font-size: 10pt;")
        splitter.addWidget(self.text)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.preview = ToolpathPreviewWidget(job)
        scroll.setWidget(self.preview)
        splitter.addWidget(scroll)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter, stretch=1)

        # 3D overlay buttons
        overlay_row = QHBoxLayout()
        self.show_3d_btn = QPushButton("Show in 3D Viewport")
        self.show_3d_btn.clicked.connect(self._push_to_viewport)
        self.show_3d_btn.setEnabled(self.viewport is not None)
        overlay_row.addWidget(self.show_3d_btn)

        self.clear_3d_btn = QPushButton("Clear 3D Overlay")
        self.clear_3d_btn.clicked.connect(self._clear_from_viewport)
        self.clear_3d_btn.setEnabled(self.viewport is not None)
        overlay_row.addWidget(self.clear_3d_btn)
        overlay_row.addStretch(1)
        layout.addLayout(overlay_row)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._refresh_display()

    def _make_double_spin(
        self, value: float, min_v: float, max_v: float, step: float, suffix: str
    ) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(min_v, max_v)
        spin.setSingleStep(step)
        spin.setValue(value)
        if suffix:
            spin.setSuffix(suffix)
        return spin

    def _on_strategy_changed(self, strategy: str) -> None:
        """Switch strategy, regenerate G-code, and refresh UI."""
        if self._updating or strategy == self.job.strategy:
            return
        self.job.strategy = strategy
        self._regenerate()

    def _on_params_changed(self, *args) -> None:
        """Apply current spinbox / checkbox values to the job and regenerate."""
        if self._updating:
            return
        job = self.job
        job.feed = float(self.feed_spin.value())
        job.plunge_feed = float(self.plunge_spin.value())
        job.stepover_fraction = float(self.stepover_spin.value())
        job.depth_of_cut = float(self.doc_spin.value())
        job.safe_z = float(self.safe_z_spin.value())
        job.spindle_speed = int(self.spindle_spin.value())
        job.lead_in_length = float(self.lead_in_spin.value())
        job.lead_out_length = float(self.lead_out_spin.value())
        job.corner_radius = float(self.corner_spin.value())
        job.adaptive_stepover = bool(self.adaptive_check.isChecked())
        job.adaptive_outer_factor = float(self.adaptive_factor_spin.value())
        self._regenerate()

    def _regenerate(self) -> None:
        """Regenerate G-code from current job state and refresh the UI."""
        try:
            self.job.generate()
        except Exception:
            # Keep previous gcode if generation fails for this combination
            pass
        self._refresh_display()

    def _refresh_display(self) -> None:
        job = self.job
        self._updating = True
        try:
            self.summary.setText(
                f"{job.operation} {job.strategy}  "
                f"{job.width}×{job.height}×{job.depth}  "
                f"tool {job.tool_diameter}  "
                f"length≈{job.estimated_length:.1f}"
            )
            self.text.setPlainText(job.gcode or "(not generated)")
            self.preview.set_job(job)
            self.preview.update()
        finally:
            self._updating = False

    def _push_to_viewport(self) -> None:
        """Push the current toolpath + stock box into the 3D viewport as overlays."""
        if self.viewport is None or not self.job.gcode:
            return
        segments = parse_gcode_paths(self.job.gcode)
        # Place the toolpath overlay at safe Z (above stock)
        z = float(self.job.safe_z) if self.job.safe_z > 0 else 0.0
        self.viewport.set_toolpath_overlay(segments, z=z)
        # Stock box: top at Z=0, extending downward by depth
        job = self.job
        self.viewport.set_stock_overlay(
            origin_x=job.origin_x,
            origin_y=job.origin_y,
            width=job.width,
            height=job.height,
            depth=job.depth,
            z_top=0.0,
        )

    def _clear_from_viewport(self) -> None:
        """Remove the toolpath and stock overlays from the 3D viewport."""
        if self.viewport is not None:
            self.viewport.clear_toolpath_overlay()
            if hasattr(self.viewport, "clear_stock_overlay"):
                self.viewport.clear_stock_overlay()


def show_toolpath_preview(job: ToolpathJob, parent=None, viewport=None) -> None:
    """Convenience launcher. Generates G-code if missing.

    Pass viewport to enable the 'Show in 3D Viewport' button.
    """
    if not job.gcode:
        try:
            job.generate()
        except Exception:
            pass
    dlg = ToolpathPreviewDialog(job, parent=parent, viewport=viewport)
    dlg.exec()
