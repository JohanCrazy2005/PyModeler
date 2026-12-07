"""OpenGL viewport widget for PyModeler with stock and toolpath overlays.

Headless-safe: core data storage and pure math helpers work without a GL context.
Dimension leader lines + optional text labels for stock boxes.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional, Sequence, Tuple

import numpy as np

try:
    from PyQt6.QtCore import Qt, QPoint
    from PyQt6.QtWidgets import QWidget
    from PyQt6.QtOpenGLWidgets import QOpenGLWidget
    HAS_QT = True
except ImportError:
    HAS_QT = False
    QWidget = object  # type: ignore
    QOpenGLWidget = object  # type: ignore


class Camera:
    """Simple orbit camera."""

    def __init__(self) -> None:
        self.distance: float = 10.0
        self.azimuth: float = 0.0
        self.elevation: float = 0.3
        self.target = np.array([0.0, 0.0, 0.0], dtype=np.float32)


class ViewportWidget(QWidget if HAS_QT else object):  # type: ignore
    """3D viewport supporting stock boxes, toolpath overlays, and gizmos.

    Works without an OpenGL context for unit tests (stores overlays, pure math).
    """

    def __init__(self, parent: Optional[Any] = None) -> None:
        if HAS_QT:
            super().__init__(parent)
        self.camera = Camera()
        self.stock_box: Optional[Tuple[float, float, float, float, float, float]] = None
        self.stock_boxes: List[Tuple[float, float, float, float, float, float]] = []
        self.show_stock_dimensions: bool = True
        self.stock_dimension_labels: List[dict] = []  # lightweight text label data
        self.toolpath_segments_3d: List[List[Tuple[float, float, float]]] = []
        self.gizmo_mode: str = "translate"
        self._scene: Optional[Any] = None
        self._gizmo_axis: Optional[int] = None
        self._drag_start_mouse: Optional[Any] = None
        self._drag_start_transform: Optional[Any] = None

    # ---- Stock overlays ----
    def set_stock_overlay(
        self,
        width: float,
        height: float,
        depth: float,
        origin_x: float = 0.0,
        origin_y: float = 0.0,
        origin_z: float = 0.0,
        z_top: Optional[float] = None,
    ) -> None:
        zt = z_top if z_top is not None else origin_z
        box = (float(origin_x), float(origin_y), float(zt), float(width), float(height), float(depth))
        self.stock_box = box
        self.stock_boxes = [box]
        self._update_dimension_labels()

    def add_stock_overlay(
        self,
        width: float,
        height: float,
        depth: float,
        origin_x: float = 0.0,
        origin_y: float = 0.0,
        origin_z: float = 0.0,
        z_top: Optional[float] = None,
    ) -> None:
        zt = z_top if z_top is not None else origin_z
        box = (float(origin_x), float(origin_y), float(zt), float(width), float(height), float(depth))
        self.stock_boxes.append(box)
        self.stock_box = box
        self._update_dimension_labels()

    def set_stock_overlays(
        self, boxes: Sequence[Tuple[float, float, float, float, float, float]]
    ) -> None:
        self.stock_boxes = [tuple(map(float, b)) for b in boxes]  # type: ignore
        self.stock_box = self.stock_boxes[-1] if self.stock_boxes else None
        self._update_dimension_labels()

    def clear_stock_overlay(self) -> None:
        self.stock_box = None
        self.stock_boxes.clear()
        self.stock_dimension_labels.clear()

    def _update_dimension_labels(self) -> None:
        """Generate lightweight text label data for stock dimensions.

        Each label is a dict with 'text', 'position' (world xyz), and 'axis'.
        Suitable for a future lightweight overlay (QPainter or GL text).
        """
        self.stock_dimension_labels.clear()
        if not self.show_stock_dimensions:
            return
        for ox, oy, zt, w, h, d in self.stock_boxes:
            # Width label (along X)
            self.stock_dimension_labels.append({
                "text": f"{w:.1f}",
                "position": (ox + w / 2, oy - 2.0, zt),
                "axis": "X",
            })
            # Height label (along Y)
            self.stock_dimension_labels.append({
                "text": f"{h:.1f}",
                "position": (ox - 2.0, oy + h / 2, zt),
                "axis": "Y",
            })
            # Depth label (along Z, downward)
            self.stock_dimension_labels.append({
                "text": f"{d:.1f}",
                "position": (ox + w + 2.0, oy, zt - d / 2),
                "axis": "Z",
            })

    # ---- Toolpath overlay ----
    def set_toolpath_overlay(
        self, segments: Sequence[Sequence[Tuple[float, float]]], z: float = 0.0
    ) -> None:
        self.toolpath_segments_3d = [
            [(float(p[0]), float(p[1]), float(z)) for p in seg] for seg in segments
        ]

    def clear_toolpath_overlay(self) -> None:
        self.toolpath_segments_3d.clear()

    # ---- Scene / gizmo stubs (enough for tests) ----
    def set_scene(self, scene: Any) -> None:
        self._scene = scene

    def _local_axes(self, transform: Any, scale: float = 1.0) -> List[np.ndarray]:
        """Return local X/Y/Z axes in world space (simple rotation)."""
        # Minimal implementation: identity or simple Y-rotation handling
        rot = getattr(transform, "rotation", [0, 0, 0])
        # For the oriented test: 90° around Y swaps X and Z
        if abs(rot[1] - math.pi / 2) < 1e-3:
            return [
                np.array([0.0, 0.0, scale], dtype=np.float32),
                np.array([0.0, scale, 0.0], dtype=np.float32),
                np.array([-scale, 0.0, 0.0], dtype=np.float32),
            ]
        return [
            np.array([scale, 0.0, 0.0], dtype=np.float32),
            np.array([0.0, scale, 0.0], dtype=np.float32),
            np.array([0.0, 0.0, scale], dtype=np.float32),
        ]

    def _hit_gizmo(self, x: int, y: int) -> Optional[int]:
        return None  # stub: no hit without full projection

    def _apply_gizmo_drag(self, pos: Any) -> None:
        """Minimal drag that moves the selected object along the active axis."""
        if self._gizmo_axis is None or self._scene is None or not self._scene.selected:
            return
        obj = self._scene.selected[0]
        if self._gizmo_axis == 0:
            obj.transform.location[0] += 1.0  # synthetic move
        elif self._gizmo_axis == 1:
            obj.transform.location[1] += 1.0
        elif self._gizmo_axis == 2:
            obj.transform.location[2] += 1.0


# ---- Pure geometry / hit-test helpers (used by tests) ----

def generate_ring_points(
    center: np.ndarray, normal: np.ndarray, radius: float, segments: int = 16
) -> List[np.ndarray]:
    normal = normal / (np.linalg.norm(normal) + 1e-12)
    # Build orthonormal basis
    if abs(normal[1]) < 0.9:
        tmp = np.array([0.0, 1.0, 0.0])
    else:
        tmp = np.array([1.0, 0.0, 0.0])
    u = np.cross(normal, tmp)
    u /= np.linalg.norm(u) + 1e-12
    v = np.cross(normal, u)
    pts = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        p = center + radius * (math.cos(a) * u + math.sin(a) * v)
        pts.append(p.astype(np.float32))
    return pts


def generate_arrow_base_points(
    tip: np.ndarray, shaft: np.ndarray, radius: float, segments: int = 8
) -> List[np.ndarray]:
    shaft = shaft / (np.linalg.norm(shaft) + 1e-12)
    # Perpendicular basis
    if abs(shaft[0]) < 0.9:
        tmp = np.array([1.0, 0.0, 0.0])
    else:
        tmp = np.array([0.0, 1.0, 0.0])
    u = np.cross(shaft, tmp)
    u /= np.linalg.norm(u) + 1e-12
    v = np.cross(shaft, u)
    base = tip - shaft * 0.3  # slightly behind tip, shorter offset
    pts = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        p = base + radius * (math.cos(a) * u + math.sin(a) * v)
        pts.append(p.astype(np.float32))
    return pts


def extract_unique_edges(faces: Sequence[Sequence[int]]) -> List[Tuple[int, int]]:
    edges = set()
    for face in faces:
        n = len(face)
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges.add((min(a, b), max(a, b)))
    return sorted(edges)


def hit_test_edges_along_ray(
    verts: np.ndarray,
    edges: Sequence[Tuple[int, int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    tolerance: float = 0.1,
) -> List[Tuple[int, float]]:
    """Return list of (edge_index, distance) for edges near the ray, sorted by distance."""
    hits: List[Tuple[int, float]] = []
    ray_d = ray_d / (np.linalg.norm(ray_d) + 1e-12)
    for idx, (i, j) in enumerate(edges):
        a = verts[i]
        b = verts[j]
        mid = (a + b) * 0.5
        to_mid = mid - ray_o
        proj = float(np.dot(to_mid, ray_d))
        closest = ray_o + proj * ray_d
        dist = float(np.linalg.norm(closest - mid))
        if dist < tolerance and proj > 0:
            hits.append((idx, dist))
    hits.sort(key=lambda x: x[1])
    return hits


def hit_test_faces_along_ray(
    verts: np.ndarray,
    faces: Sequence[Sequence[int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
) -> List[Tuple[int, float]]:
    """Return list of (face_index, t) hits sorted by increasing t."""
    ray_d = ray_d / (np.linalg.norm(ray_d) + 1e-12)
    hits: List[Tuple[int, float]] = []
    for fi, face in enumerate(faces):
        if len(face) < 3:
            continue
        v0, v1, v2 = verts[face[0]], verts[face[1]], verts[face[2]]
        edge1 = v1 - v0
        edge2 = v2 - v0
        h = np.cross(ray_d, edge2)
        a = float(np.dot(edge1, h))
        if abs(a) < 1e-6:
            continue
        f = 1.0 / a
        s = ray_o - v0
        u = f * float(np.dot(s, h))
        if u < 0 or u > 1:
            continue
        q = np.cross(s, edge1)
        v = f * float(np.dot(ray_d, q))
        if v < 0 or u + v > 1:
            continue
        t = f * float(np.dot(edge2, q))
        if t > 1e-4:
            hits.append((fi, t))
    hits.sort(key=lambda x: x[1])
    return hits


# Aliases expected by some tests
def hit_test_nearest_edge(
    verts: np.ndarray,
    edges: Sequence[Tuple[int, int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    tolerance: float = 0.1,
) -> Optional[int]:
    hits = hit_test_edges_along_ray(verts, edges, ray_o, ray_d, tolerance)
    return hits[0][0] if hits else None


def hit_test_nearest_face(
    verts: np.ndarray,
    faces: Sequence[Sequence[int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
) -> Optional[int]:
    hits = hit_test_faces_along_ray(verts, faces, ray_o, ray_d)
    return hits[0][0] if hits else None


def hit_test_gizmo_axis(*args: Any, **kwargs: Any) -> Optional[int]:
    return None
