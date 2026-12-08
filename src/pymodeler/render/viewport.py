"""Minimal viewport widget that supports toolpath / stock overlays.

Full moderngl rendering is deferred; this class stores the overlay data
so the rest of the application and tests can wire toolpaths into the 3D view.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from PyQt6.QtWidgets import QWidget


class Camera:
    """Simple orbital camera stub."""

    def __init__(self) -> None:
        self.distance: float = 200.0
        self.azimuth: float = 45.0
        self.elevation: float = 30.0


class ViewportWidget(QWidget):
    """Placeholder OpenGL viewport that stores overlay data for later rendering."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.camera = Camera()
        self.toolpath_segments_3d: List[List[Tuple[float, float, float]]] = []
        self.stock_box: Optional[Tuple[float, float, float, float, float, float]] = None
        self.setMinimumSize(200, 150)

    def set_toolpath_overlay(
        self,
        segments: Sequence[Sequence[Tuple[float, float]]],
        z: float = 0.0,
    ) -> None:
        """Store 2D path segments lifted to a constant Z for 3D overlay."""
        self.toolpath_segments_3d = [
            [(float(p[0]), float(p[1]), float(z)) for p in seg] for seg in segments
        ]
        self.update()

    def clear_toolpath_overlay(self) -> None:
        self.toolpath_segments_3d = []
        self.update()

    def set_stock_overlay(
        self,
        width: float,
        height: float,
        depth: float,
        origin_x: float = 0.0,
        origin_y: float = 0.0,
        origin_z: float = 0.0,
    ) -> None:
        """Store an axis-aligned stock box for wireframe overlay."""
        self.stock_box = (
            float(origin_x),
            float(origin_y),
            float(origin_z),
            float(width),
            float(height),
            float(depth),
        )
        self.update()

    def clear_stock_overlay(self) -> None:
        self.stock_box = None
        self.update()
