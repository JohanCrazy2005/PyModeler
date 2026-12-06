"""Dialog for generating and previewing branched sheet-metal flat patterns.

Includes an interactive QPainter canvas with zoom/pan, arc highlighting,
and dimension labels for flange lengths.
"""
from __future__ import annotations

from typing import Optional, List, Tuple

from PyQt6.QtCore import Qt, QPointF, QPoint
from PyQt6.QtGui import QColor, QPainter, QPen, QFont, QWheelEvent, QMouseEvent
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QDoubleSpinBox,
)

from pymodeler.core.sheet_metal import generate_branched_flat_pattern, export_branched_flat_pattern_to_dxf


class FlatPatternCanvas(QWidget):
    """Interactive canvas that draws polylines and arcs from a flat-pattern dict.

    Supports mouse-wheel zoom (centered on cursor) and drag-to-pan.
    Straight flanges get dimension labels; bend arcs are highlighted.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.pattern: Optional[dict] = None
        self.setMinimumSize(280, 200)
        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(self.backgroundRole(), QColor(250, 250, 250))
        self.setPalette(pal)
        self.setMouseTracking(True)

        # View transform: user scale + pan offset (screen pixels)
        self._user_scale = 1.0
        self._pan = QPointF(0.0, 0.0)
        self._dragging = False
        self._last_mouse = QPoint()
        self._fit_scale = 1.0
        self._fit_origin = QPointF(0.0, 0.0)

    def set_pattern(self, pattern: Optional[dict]) -> None:
        self.pattern = pattern
        self.reset_view()
        self.update()

    def reset_view(self) -> None:
        """Fit the pattern to the current widget size and reset pan/zoom."""
        self._user_scale = 1.0
        self._pan = QPointF(0.0, 0.0)
        self._compute_fit()
        self.update()

    def _compute_fit(self) -> None:
        if not self.pattern or not self.pattern.get("polylines"):
            self._fit_scale = 1.0
            self._fit_origin = QPointF(self.width() / 2.0, self.height() / 2.0)
            return
        all_pts: List[Tuple[float, float]] = []
        for poly in self.pattern["polylines"]:
            all_pts.extend(poly)
        if not all_pts:
            return
        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        span_x = max(max_x - min_x, 1e-3)
        span_y = max(max_y - min_y, 1e-3)
        margin = 40
        avail_w = max(self.width() - 2 * margin, 10)
        avail_h = max(self.height() - 2 * margin, 10)
        self._fit_scale = min(avail_w / span_x, avail_h / span_y)
        cx = (min_x + max_x) / 2.0
        cy = (min_y + max_y) / 2.0
        self._fit_origin = QPointF(
            self.width() / 2.0 - cx * self._fit_scale,
            self.height() / 2.0 + cy * self._fit_scale,
        )

    def _to_screen(self, px: float, py: float) -> QPointF:
        scale = self._fit_scale * self._user_scale
        ox = self._fit_origin.x() + self._pan.x()
        oy = self._fit_origin.y() + self._pan.y()
        return QPointF(ox + px * scale, oy - py * scale)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        if not self.pattern or not self.pattern.get("polylines"):
            painter.setPen(QColor(140, 140, 140))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No pattern generated\n(Wheel=zoom, drag=pan)")
            return

        # Recompute fit if size changed significantly
        self._compute_fit()

        # Draw arcs first (highlighted, thicker)
        arc_pen = QPen(QColor(200, 80, 40), 2.4)
        painter.setPen(arc_pen)
        for arc in self.pattern.get("arcs", []):
            # Prefer sampled points from matching polyline if available; otherwise approximate
            # For now draw using the stored sampled polylines that follow each arc.
            pass  # arcs are already in polylines; we highlight by length later

        # Draw all polylines; color short ones (likely arcs) differently
        for poly in self.pattern["polylines"]:
            if len(poly) < 2:
                continue
            is_arc = len(poly) > 3  # sampled arcs have more points
            pen = QPen(QColor(200, 80, 40) if is_arc else QColor(30, 90, 180), 2.0 if is_arc else 1.6)
            painter.setPen(pen)
            for i in range(len(poly) - 1):
                p1 = self._to_screen(*poly[i])
                p2 = self._to_screen(*poly[i + 1])
                painter.drawLine(p1, p2)

        # Dimension labels on straight flanges (exactly 2 points)
        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)
        painter.setPen(QColor(40, 40, 40))
        for poly in self.pattern["polylines"]:
            if len(poly) == 2:
                p1, p2 = poly
                mid_x = (p1[0] + p2[0]) / 2.0
                mid_y = (p1[1] + p2[1]) / 2.0
                length = ((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2) ** 0.5
                sp = self._to_screen(mid_x, mid_y)
                painter.drawText(int(sp.x()) + 4, int(sp.y()) - 4, f"{length:.1f}")

        # Overall developed length
        total = self.pattern.get("total_length", 0)
        painter.setPen(QColor(80, 80, 80))
        painter.drawText(8, 16, f"Developed length: {total:.1f}   (zoom {self._user_scale:.2f}x)")

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else 1 / 1.15
        # Zoom toward cursor
        mouse = event.position()
        old_scale = self._user_scale
        self._user_scale = max(0.1, min(20.0, self._user_scale * factor))
        # Adjust pan so the point under cursor stays fixed
        scale_ratio = self._user_scale / old_scale
        self._pan = QPointF(
            mouse.x() - scale_ratio * (mouse.x() - self._pan.x()),
            mouse.y() - scale_ratio * (mouse.y() - self._pan.y()),
        )
        self.update()
        event.accept()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._last_mouse = event.pos()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._dragging:
            delta = event.pos() - self._last_mouse
            self._pan += QPointF(delta.x(), delta.y())
            self._last_mouse = event.pos()
            self.update()
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self.reset_view()
        event.accept()


class BranchedFlatPatternDialog(QDialog):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Branched Flat Pattern")
        self.resize(900, 600)
        self.pattern: Optional[dict] = None

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.thickness = QDoubleSpinBox()
        self.thickness.setRange(0.1, 10.0)
        self.thickness.setValue(1.0)
        form.addRow("Thickness:", self.thickness)

        self.radius = QDoubleSpinBox()
        self.radius.setRange(0.1, 20.0)
        self.radius.setValue(1.0)
        form.addRow("Bend radius:", self.radius)

        self.k_factor = QDoubleSpinBox()
        self.k_factor.setRange(0.0, 0.5)
        self.k_factor.setValue(0.33)
        self.k_factor.setSingleStep(0.01)
        form.addRow("K-factor:", self.k_factor)

        sample_btn = QPushButton("Load sample Y-tree")
        sample_btn.clicked.connect(self._load_sample)
        form.addRow(sample_btn)

        fit_btn = QPushButton("Fit view")
        fit_btn.clicked.connect(self._fit_view)
        form.addRow(fit_btn)
        layout.addLayout(form)

        self.tree_view = QTextEdit()
        self.tree_view.setPlaceholderText('{"length": 20, "children": [...]}')
        self.tree_view.setMaximumHeight(100)
        layout.addWidget(QLabel("Tree (JSON):"))
        layout.addWidget(self.tree_view)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.summary = QTextEdit()
        self.summary.setReadOnly(True)
        self.summary.setPlaceholderText("Generated pattern summary will appear here")
        splitter.addWidget(self.summary)

        self.canvas = FlatPatternCanvas()
        splitter.addWidget(self.canvas)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, stretch=1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        gen_btn = QPushButton("Generate")
        gen_btn.clicked.connect(self._generate)
        buttons.addButton(gen_btn, QDialogButtonBox.ButtonRole.ActionRole)
        dxf_btn = QPushButton("Export DXF text")
        dxf_btn.clicked.connect(self._export_dxf)
        buttons.addButton(dxf_btn, QDialogButtonBox.ButtonRole.ActionRole)
        layout.addWidget(buttons)

    def _fit_view(self) -> None:
        self.canvas.reset_view()

    def _load_sample(self) -> None:
        sample = {
            "name": "base",
            "length": 40,
            "children": [
                {
                    "bend_angle_deg": 90,
                    "node": {
                        "name": "left",
                        "length": 25,
                        "children": [
                            {
                                "bend_angle_deg": -45,
                                "node": {"length": 15}
                            }
                        ]
                    }
                },
                {
                    "bend_angle_deg": -90,
                    "node": {"name": "right", "length": 20}
                }
            ]
        }
        import json
        self.tree_view.setPlainText(json.dumps(sample, indent=2))

    def _generate(self) -> None:
        import json
        try:
            tree = json.loads(self.tree_view.toPlainText() or "{}")
            self.pattern = generate_branched_flat_pattern(
                tree,
                thickness=self.thickness.value(),
                radius=self.radius.value(),
                k_factor=self.k_factor.value(),
            )
            n_poly = len(self.pattern.get("polylines", []))
            total = self.pattern.get("total_length", 0)
            summary = (
                f"Polylines: {n_poly}\n"
                f"Total developed length: {total:.2f}\n"
                f"Arcs: {len(self.pattern.get('arcs', []))}\n"
            )
            if self.pattern.get("polylines"):
                summary += "First polyline: " + str(self.pattern["polylines"][0][:4])
            self.summary.setPlainText(summary)
            self.canvas.set_pattern(self.pattern)
        except Exception as e:
            self.summary.setPlainText(f"Error: {e}")
            self.pattern = None
            self.canvas.set_pattern(None)

    def _export_dxf(self) -> None:
        if not self.pattern:
            self._generate()
        if self.pattern:
            dxf = export_branched_flat_pattern_to_dxf(self.pattern)
            self.summary.setPlainText(dxf)

    def get_pattern(self) -> Optional[dict]:
        return self.pattern


def show_branched_flat_pattern_dialog(parent: Optional[QWidget] = None) -> Optional[dict]:
    dlg = BranchedFlatPatternDialog(parent)
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.get_pattern()
    return None
