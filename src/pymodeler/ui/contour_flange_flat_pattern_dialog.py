"""Dialog for generating and previewing Contour Flange flat patterns.

Uses the interactive FlatPatternCanvas style for zoom/pan of the developed strip
including optional bend-allowance notches.
"""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt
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
    QCheckBox,
)

from pymodeler.core.flange_feature import ContourFlangeFeature


class ContourFlatCanvas(QWidget):
    """Simple interactive canvas for contour-flange flat-pattern polylines."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.pattern: Optional[dict] = None
        self.setMinimumSize(280, 200)
        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(self.backgroundRole(), QColor(250, 250, 250))
        self.setPalette(pal)
        self.setMouseTracking(True)

        self._user_scale = 1.0
        self._pan = None
        self._dragging = False
        self._last_mouse = None
        self._fit_scale = 1.0
        self._fit_origin = None

    def set_pattern(self, pattern: Optional[dict]) -> None:
        self.pattern = pattern
        self.reset_view()
        self.update()

    def reset_view(self) -> None:
        from PyQt6.QtCore import QPointF
        self._user_scale = 1.0
        self._pan = QPointF(0.0, 0.0)
        self._compute_fit()
        self.update()

    def _compute_fit(self) -> None:
        from PyQt6.QtCore import QPointF
        if not self.pattern or not self.pattern.get("polylines"):
            self._fit_scale = 1.0
            self._fit_origin = QPointF(self.width() / 2.0, self.height() / 2.0)
            return
        all_pts = []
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

    def _to_screen(self, px: float, py: float):
        from PyQt6.QtCore import QPointF
        scale = self._fit_scale * self._user_scale
        ox = self._fit_origin.x() + self._pan.x()
        oy = self._fit_origin.y() + self._pan.y()
        return QPointF(ox + px * scale, oy - py * scale)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.pattern or not self.pattern.get("polylines"):
            painter.setPen(QColor(140, 140, 140))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No pattern\n(Wheel=zoom, drag=pan)")
            return

        self._compute_fit()

        for poly in self.pattern["polylines"]:
            if len(poly) < 2:
                continue
            is_notch = len(poly) == 5 and poly[0] == poly[-1]
            pen = QPen(QColor(180, 60, 40) if is_notch else QColor(30, 90, 180), 1.8)
            painter.setPen(pen)
            for i in range(len(poly) - 1):
                p1 = self._to_screen(*poly[i])
                p2 = self._to_screen(*poly[i + 1])
                painter.drawLine(p1, p2)

        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)
        painter.setPen(QColor(40, 40, 40))
        total = self.pattern.get("total_length", 0)
        painter.drawText(8, 16, f"Developed length: {total:.1f}   (zoom {self._user_scale:.2f}x)")

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        from PyQt6.QtCore import QPointF
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else 1 / 1.15
        mouse = event.position()
        old_scale = self._user_scale
        self._user_scale = max(0.1, min(20.0, self._user_scale * factor))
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
        from PyQt6.QtCore import QPointF
        if self._dragging and self._last_mouse is not None:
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


class ContourFlangeFlatPatternDialog(QDialog):
    def __init__(self, parent=None, feature: Optional[ContourFlangeFeature] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Contour Flange Flat Pattern")
        self.resize(900, 600)
        self.feature = feature
        self.pattern: Optional[dict] = None

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.k_factor = QDoubleSpinBox()
        self.k_factor.setRange(0.0, 0.5)
        self.k_factor.setValue(0.33)
        self.k_factor.setSingleStep(0.01)
        form.addRow("K-factor:", self.k_factor)

        self.include_reliefs = QCheckBox("Include relief notches")
        self.include_reliefs.setChecked(True)
        form.addRow(self.include_reliefs)

        self.pin_check = QCheckBox("Pin dialog (keep current feature on selection change)")
        self.pin_check.setChecked(False)
        self.pin_check.setToolTip(
            "When pinned, the dialog stays on the current Contour Flange even if you select a different feature. "
            "Unpinned dialogs auto-update when another Contour Flange is selected."
        )
        form.addRow(self.pin_check)

        self.relief_width = QDoubleSpinBox()
        self.relief_width.setRange(0.1, 20.0)
        self.relief_width.setValue(2.0)
        form.addRow("Relief width:", self.relief_width)

        self.relief_depth = QDoubleSpinBox()
        self.relief_depth.setRange(0.1, 20.0)
        self.relief_depth.setValue(1.5)
        form.addRow("Relief depth:", self.relief_depth)

        sample_btn = QPushButton("Load sample L-contour")
        sample_btn.clicked.connect(self._load_sample)
        form.addRow(sample_btn)

        fit_btn = QPushButton("Fit view")
        fit_btn.clicked.connect(self._fit_view)
        form.addRow(fit_btn)
        layout.addLayout(form)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.summary = QTextEdit()
        self.summary.setReadOnly(True)
        self.summary.setPlaceholderText("Pattern summary appears here")
        splitter.addWidget(self.summary)

        self.canvas = ContourFlatCanvas()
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
        layout.addWidget(buttons)

        if feature is not None:
            self._generate()

    def _fit_view(self) -> None:
        self.canvas.reset_view()

    def _load_sample(self) -> None:
        self.feature = ContourFlangeFeature(
            points=[[0, 0, 0], [40, 0, 0], [40, 25, 0]],
            distance=12.0,
            angle_deg=90.0,
            thickness=1.5,
            name="Sample L",
        )
        self._generate()

    def _generate(self) -> None:
        if self.feature is None:
            self.summary.setPlainText("No ContourFlangeFeature loaded. Use 'Load sample' or pass one.")
            return
        try:
            self.pattern = self.feature.generate_flat_pattern(
                k_factor=self.k_factor.value(),
                include_reliefs=self.include_reliefs.isChecked(),
                relief_width=self.relief_width.value(),
                relief_depth=self.relief_depth.value(),
            )
            n_poly = len(self.pattern.get("polylines", []))
            total = self.pattern.get("total_length", 0)
            n_corners = len(self.pattern.get("corner_angles_deg", []))
            summary = (
                f"Polylines: {n_poly}\n"
                f"Total developed length: {total:.2f}\n"
                f"Width: {self.pattern.get('width', 0):.2f}\n"
                f"Corners: {n_corners}\n"
                f"Bend allowances: {self.pattern.get('bend_allowances', [])}\n"
            )
            self.summary.setPlainText(summary)
            self.canvas.set_pattern(self.pattern)
        except Exception as e:
            self.summary.setPlainText(f"Error: {e}")
            self.pattern = None
            self.canvas.set_pattern(None)

    def is_pinned(self) -> bool:
        """Return True if the user has pinned this dialog to its current feature."""
        return getattr(self, "pin_check", None) is not None and self.pin_check.isChecked()

    def update_feature(self, feature: ContourFlangeFeature) -> None:
        """Replace the current feature and regenerate the preview (for live PropertyPanel updates)."""
        self.feature = feature
        self._generate()

    def get_pattern(self) -> Optional[dict]:
        return self.pattern


def show_contour_flange_flat_pattern(
    feature: Optional[ContourFlangeFeature] = None,
    parent=None,
) -> Optional[dict]:
    dlg = ContourFlangeFlatPatternDialog(parent, feature=feature)
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.get_pattern()
    return None
