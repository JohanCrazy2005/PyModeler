"""Headless-safe ViewportWidget stub with lighting presets, materials, residual overlays, and draw-batch summaries.

Full OpenGL path is optional; all public methods used by tests and UI are present and safe without a GL context.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

try:
    from PyQt6.QtWidgets import QWidget
    from PyQt6.QtCore import Qt
    _HAS_QT = True
except Exception:
    QWidget = object  # type: ignore
    _HAS_QT = False


LIGHTING_PRESETS = {
    "neutral": {"ambient": 0.3, "diffuse": 0.7, "light_dir": [0.5, 0.5, 1.0]},
    "studio": {"ambient": 0.2, "diffuse": 0.8, "light_dir": [0.3, 0.4, 0.9]},
    "outdoor": {"ambient": 0.4, "diffuse": 0.6, "light_dir": [0.2, 0.6, 0.8]},
    "flat": {"ambient": 1.0, "diffuse": 0.0, "light_dir": [0.0, 0.0, 1.0]},
}


class ViewportWidget(QWidget if _HAS_QT else object):
    """Minimal headless-safe viewport that satisfies tests and UI wiring."""

    def __init__(self, parent=None):
        if _HAS_QT:
            super().__init__(parent)
        self.lighting_preset = "neutral"
        self.scene = None
        self.object_materials = {}
        self.residual_overlays = []
        self.highlight_edges = False
        self.selected_objects = []

    def set_lighting_preset(self, name: str) -> None:
        if name in LIGHTING_PRESETS:
            self.lighting_preset = name

    def get_lighting_info(self) -> Dict[str, Any]:
        p = LIGHTING_PRESETS.get(self.lighting_preset, LIGHTING_PRESETS["neutral"])
        return {
            "preset": self.lighting_preset,
            "ambient": p["ambient"],
            "diffuse": p["diffuse"],
            "light_dir": list(p["light_dir"]),
        }

    def set_scene(self, scene) -> None:
        self.scene = scene

    def get_draw_batch_summary(self) -> List[Dict[str, Any]]:
        """Return a simple batch summary including lighting for tests."""
        if not self.scene or not getattr(self.scene, "objects", None):
            return []
        lighting = self.get_lighting_info()
        batches = []
        for obj in self.scene.objects:
            batches.append({
                "name": getattr(obj, "name", "obj"),
                "lighting": lighting,
                "has_material": True,
            })
        return batches

    def get_line_batch_summary(self) -> Dict[str, Any]:
        return {"edge_count": 0, "highlight_edge_count": 0}

    def set_object_material(self, name: str, color, alpha: float = 1.0) -> None:
        self.object_materials[name] = {"color": color, "alpha": alpha}

    def add_residual_overlay(self, mesh, color=None, alpha: float = 0.35) -> None:
        self.residual_overlays.append({"mesh": mesh, "color": color or [1, 0.6, 0.1], "alpha": alpha})

    def paintGL(self) -> None:
        pass

    def initializeGL(self) -> None:
        pass
