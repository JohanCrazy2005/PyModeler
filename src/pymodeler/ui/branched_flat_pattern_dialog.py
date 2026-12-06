"""Dialog for generating and previewing branched sheet-metal flat patterns.

Includes a simple QPainter canvas that draws the generated polylines
so the user can see the flat pattern geometrically, not just as text.
"""
from __future__ import annotations

from typing import Optional, List, Tuple

from PyQt6.QtCore import Qt, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen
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
    """Minimal canvas that draws polylines from a flat-pattern dict."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.pattern: Optional[dict] = None
        self.setMinimumSize(280, 200)
        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(self.backgroundRole(), QColor(250, 250, 250))
        self.setPalette(pal)

    def set_pattern(self, pattern: Optional[dict]) -> None:
        self.pattern = pattern
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.pattern or not self.pattern.get("polylines"):
            painter.setPen(QColor(140, 140, 140))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No pattern generated")
            return

        # Collect all points for bounding box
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

        margin = 20
        avail_w = self.width() - 2 * margin
        avail_h = self.height() - 2 * margin
        scale = min(avail_w / span_x, avail_h / span_y)
        cx = (min_x + max_x) / 2.0
        cy = (min_y + max_y) / 2.0
        origin_x = self.width() / 2.0 - cx * scale
        origin_y = self.height() / 2.0 + cy * scale

        def to_screen(px: float, py: float) -> QPointF:
            return QPointF(origin_x + px * scale, origin_y - py * scale)

        painter.setPen(QPen(QColor(30, 90, 180), 1.8))
        for poly in self.pattern["polylines"]:
            if len(poly) < 2:
                continue
            for i in range(len(poly) - 1):
                p1 = to_screen(*poly[i])
                p2 = to_screen(*poly[i + 1])
                painter.drawLine(p1, p2)

        # Simple length label
        total = self.pattern.get("total_length", 0)
        painter.setPen(QColor(80, 80, 80))
        painter.drawText(8, 16, f"Developed length: {total:.1f}")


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
