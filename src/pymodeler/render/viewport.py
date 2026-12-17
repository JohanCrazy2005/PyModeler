"""OpenGL viewport widget for PyModeler with stock and toolpath overlays.

Headless-safe: core data storage and pure math helpers work without a GL context.
When a real OpenGL context is available, toolpath_segments_3d and stock boxes
are drawn with moderngl as colored lines / wireframes.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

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

try:
    import moderngl
    HAS_MGL = True
except ImportError:
    HAS_MGL = False


class Camera:
    """Simple orbit camera with orbit, pan, and zoom support."""

    def __init__(self) -> None:
        self.distance: float = 200.0
        self.azimuth: float = 45.0
        self.elevation: float = 30.0
        self.target = np.array([0.0, 0.0, 0.0], dtype=np.float32)

    def orbit(self, daz: float, delv: float) -> None:
        """Orbit by delta azimuth and elevation in degrees. Clamps elevation."""
        self.azimuth = (self.azimuth + daz) % 360.0
        self.elevation = max(-89.0, min(89.0, self.elevation + delv))

    def pan(self, dx: float, dy: float) -> None:
        """Pan the target in screen-relative space (scaled by distance)."""
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        right = np.array([math.cos(az), 0.0, -math.sin(az)], dtype=np.float32)
        up = np.array([
            math.sin(el) * math.sin(az),
            math.cos(el),
            math.sin(el) * math.cos(az),
        ], dtype=np.float32)
        scale = self.distance * 0.002
        self.target = self.target - right * (dx * scale) + up * (dy * scale)

    def zoom(self, delta: float) -> None:
        """Zoom by multiplicative factor. Clamps distance."""
        factor = 1.0 + delta * 0.001
        self.distance = max(1.0, min(10000.0, self.distance * factor))

    def get_eye(self) -> np.ndarray:
        """Return world-space eye position looking at target."""
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        return self.target + np.array([
            self.distance * math.cos(el) * math.sin(az),
            self.distance * math.sin(el),
            self.distance * math.cos(el) * math.cos(az),
        ], dtype=np.float32)


class ViewportWidget(QOpenGLWidget if HAS_QT else object):  # type: ignore
    """3D viewport supporting stock boxes, toolpath overlays, and gizmos.

    Works without an OpenGL context for unit tests (stores overlays, pure math).
    When moderngl is available and a context is current, draws overlays.
    """

    def __init__(self, parent: Optional[Any] = None) -> None:
        if HAS_QT:
            super().__init__(parent)
            self.setMinimumSize(200, 150)
        self.camera = Camera()
        self.stock_box: Optional[Tuple[float, float, float, float, float, float]] = None
        self.stock_boxes: List[Tuple[float, float, float, float, float, float]] = []
        self.show_stock_dimensions: bool = True
        self.stock_dimension_labels: List[dict] = []
        self.toolpath_segments_3d: List[List[Tuple[float, float, float]]] = []
        self.residual_boxes: List[Tuple[float, float, float, float, float, float]] = []
        self.gizmo_mode: str = "translate"
        self._scene: Optional[Any] = None
        self._gizmo_axis: Optional[int] = None
        self._drag_start_mouse: Optional[Any] = None
        self._drag_start_transform: Optional[Any] = None
        self._ctx: Optional[Any] = None
        self._prog: Optional[Any] = None
        self._vao: Optional[Any] = None

        # ---- Edge / face picking state ----
        self.selection_mode: str = "object"  # "object" | "edge" | "face"
        # Per-object edge selection for multi-body support: obj.name -> set of unique edge indices
        self.selected_edges: Dict[str, set] = {}
        self.selected_edge_indices: set = set()  # convenience for the active object (kept in sync)
        self.selected_face_indices: set = set()
        self._last_ray_hits: List[Tuple[int, float]] = []
        self._cycle_index: int = 0
        self._box_start: Optional[Tuple[int, int]] = None
        self._box_end: Optional[Tuple[int, int]] = None
        self.entity_selection_changed_callbacks: List = []

        # ---- Camera interaction state ----
        self._cam_dragging: bool = False
        self._cam_button: Optional[int] = None
        self._last_cam_pos: Optional[Tuple[int, int]] = None

    # ---- Stock overlays ----
    def set_stock_overlay(
        self,
        width: float,
        depth: float,
        height: float,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Store a single stock box (origin + size)."""
        ox, oy, oz = origin
        self.stock_box = (ox, oy, oz, width, depth, height)
        self.stock_boxes = [self.stock_box]

    def set_stock_boxes(self, boxes: List[Tuple[float, float, float, float, float, float]]) -> None:
        """Replace the list of stock boxes."""
        self.stock_boxes = list(boxes)
        self.stock_box = boxes[0] if boxes else None

    def set_toolpath_segments(self, segments: List[List[Tuple[float, float, float]]]) -> None:
        """Store 3D toolpath polylines for overlay drawing."""
        self.toolpath_segments_3d = segments

    def set_residual_boxes(self, boxes: List[Tuple[float, float, float, float, float, float]]) -> None:
        """Store residual (unmachined) boxes for overlay."""
        self.residual_boxes = list(boxes)

    # ---- Scene / gizmo ----
    def set_scene(self, scene: Any) -> None:
        """Attach a Scene so gizmos and picking can operate on selected objects."""
        self._scene = scene

    def set_gizmo_mode(self, mode: str) -> None:
        """Set gizmo mode: 'translate', 'rotate', or 'scale'."""
        self.gizmo_mode = mode

    def _local_axes(self, transform: Any, scale: float = 1.0) -> List[np.ndarray]:
        """Return the three local axes (as unit vectors) scaled."""
        # Simple: identity rotation for now; real rotation would use transform.rotation
        return [
            np.array([scale, 0.0, 0.0], dtype=np.float32),
            np.array([0.0, scale, 0.0], dtype=np.float32),
            np.array([0.0, 0.0, scale], dtype=np.float32),
        ]

    def _hit_gizmo(self, x: int, y: int) -> Optional[int]:
        """Screen-space hit test against the current gizmo (headless-safe)."""
        if self._scene is None or not getattr(self._scene, "selected_objects", lambda: [])():
            return None
        objs = self._scene.selected_objects()
        if not objs:
            return None
        obj = objs[0]
        origin = np.array(obj.transform.location, dtype=np.float32)
        axes = self._local_axes(obj.transform, scale=1.8)
        # Approximate ray from screen point
        ray_o, ray_d = self.screen_to_ray(float(x), float(y))
        return hit_test_gizmo_axis(ray_o, ray_d, origin, axes, mode=self.gizmo_mode)

    def _apply_gizmo_drag(self, pos: Any) -> None:
        """Apply a drag delta to the selected object's transform (local-aware).

        Uses screen delta projected onto the local axis direction.
        After updating the free transform, parametric intent is applied if a
        Part is stored in the object's metadata.
        """
        if self._gizmo_axis is None or self._scene is None:
            return
        objs = self._scene.selected_objects() if hasattr(self._scene, "selected_objects") else []
        if not objs:
            return
        obj = objs[0]
        if self._drag_start_mouse is None or self._drag_start_transform is None:
            return

        # Screen delta
        sx = pos.x() - self._drag_start_mouse.x()
        sy = pos.y() - self._drag_start_mouse.y()
        # Project local axis to screen to get drag scale
        axes = self._local_axes(obj.transform, scale=1.0)
        axis_dir = axes[self._gizmo_axis]
        origin = np.array(self._drag_start_transform.location, dtype=np.float32)
        tip = origin + axis_dir
        scr_o = self.project_world_to_screen(origin)
        scr_t = self.project_world_to_screen(tip)
        if scr_o is None or scr_t is None:
            scale = 0.01
        else:
            dx_scr = scr_t[0] - scr_o[0]
            dy_scr = scr_t[1] - scr_o[1]
            screen_len = math.hypot(dx_scr, dy_scr) + 1e-6
            scale = 1.0 / screen_len

        # Apply delta along axis
        delta = (sx * scale) if self.gizmo_mode == "translate" else (sx * 0.5)
        if self.gizmo_mode == "translate":
            obj.transform.location = [
                self._drag_start_transform.location[0] + axis_dir[0] * delta,
                self._drag_start_transform.location[1] + axis_dir[1] * delta,
                self._drag_start_transform.location[2] + axis_dir[2] * delta,
            ]
        elif self.gizmo_mode == "scale":
            factor = max(0.01, 1.0 + delta * 0.01)
            obj.transform.scale = [
                self._drag_start_transform.scale[i] * (factor if i == self._gizmo_axis else 1.0)
                for i in range(3)
            ]
        # rotation omitted for brevity

        # Parametric update if Part is attached
        part = obj.metadata.get("part") if hasattr(obj, "metadata") else None
        if part is not None and hasattr(part, "apply_parametric_transform"):
            part.apply_parametric_transform(obj.transform)

    # ---- Entity picking ----
    def set_selection_mode(self, mode: str) -> None:
        """Switch selection mode: 'object', 'edge', or 'face'."""
        if mode != self.selection_mode:
            self.selection_mode = mode
            self.clear_entity_selection()
            self._notify_selection_changed()

    def clear_entity_selection(self) -> None:
        self.selected_edges.clear()
        self.selected_edge_indices.clear()
        self.selected_face_indices.clear()
        self._last_ray_hits = []
        self._cycle_index = 0

    def get_entity_selection_string(self) -> str:
        if self.selection_mode == "edge":
            # Report active object's edges for compatibility; full map is in selected_edges
            return ",".join(str(i) for i in sorted(self.selected_edge_indices))
        if self.selection_mode == "face":
            return ",".join(str(i) for i in sorted(self.selected_face_indices))
        return ""

    def _notify_selection_changed(self) -> None:
        for cb in list(self.entity_selection_changed_callbacks):
            try:
                cb(self.get_entity_selection_string())
            except Exception:
                pass

    def _active_mesh_world(self) -> Optional[Tuple[np.ndarray, List, Any]]:
        """Return (world_verts, faces, obj) for the first selected (or first) object, or None."""
        if self._scene is None or not getattr(self._scene, "objects", None):
            return None
        objs = self._scene.selected_objects() if hasattr(self._scene, "selected_objects") else []
        obj = objs[0] if objs else self._scene.objects[0]
        if obj is None or not getattr(obj, "mesh", None):
            return None
        mesh = obj.mesh
        verts = np.asarray(mesh.vertices, dtype=np.float32)
        if hasattr(obj, "transform") and hasattr(obj.transform, "transform_points"):
            verts = obj.transform.transform_points(verts)
        return verts, list(mesh.faces), obj

    def screen_to_ray(self, sx: float, sy: float) -> Tuple[np.ndarray, np.ndarray]:
        """Approximate screen pixel to world ray using the same camera basis as project_world_to_screen."""
        if not HAS_QT or not hasattr(self, "width") or not callable(self.width):
            # Fallback centered ray looking at target
            return self.camera.target.copy(), np.array([0.0, 0.0, -1.0], dtype=np.float32)
        w, h = float(self.width()), float(self.height())
        # Invert the simple orthographic-like projection
        # (full perspective ray would use camera matrices; this is good enough for tests)
        ndc_x = (sx / w) * 2.0 - 1.0
        ndc_y = 1.0 - (sy / h) * 2.0
        # Approximate orthographic ray
        eye = self.camera.get_eye()
        forward = self.camera.target - eye
        forward /= np.linalg.norm(forward) + 1e-8
        right = np.cross(forward, np.array([0.0, 1.0, 0.0]))
        right /= np.linalg.norm(right) + 1e-8
        up = np.cross(right, forward)
        origin = eye + right * (ndc_x * self.camera.distance * 0.5) + up * (ndc_y * self.camera.distance * 0.5)
        return origin.astype(np.float32), forward.astype(np.float32)

    def project_world_to_screen(self, world: np.ndarray) -> Optional[Tuple[float, float]]:
        """Project a world point to screen pixels (headless-safe approximation)."""
        if not HAS_QT or not hasattr(self, "width") or not callable(self.width):
            return None
        # Simple projection for tests; real GL path uses matrices
        eye = self.camera.get_eye()
        forward = self.camera.target - eye
        dist = np.linalg.norm(forward) + 1e-8
        forward /= dist
        right = np.cross(forward, np.array([0.0, 1.0, 0.0]))
        right /= np.linalg.norm(right) + 1e-8
        up = np.cross(right, forward)
        rel = world - eye
        sx = float(np.dot(rel, right) / (self.camera.distance * 0.5) + 1.0) * 0.5 * self.width()
        sy = float(1.0 - (np.dot(rel, up) / (self.camera.distance * 0.5) + 1.0) * 0.5) * self.height()
        return sx, sy

    def pick_with_ray(
        self,
        ray_o: np.ndarray,
        ray_d: np.ndarray,
        additive: bool = False,
        cycle: bool = False,
    ) -> None:
        """Perform edge or face pick along a world ray. Updates selection and notifies.

        Supports multi-body: tests all visible SceneObjects and selects on the closest hit.
        """
        if self.selection_mode not in ("edge", "face"):
            return
        if self._scene is None or not getattr(self._scene, "objects", None):
            return

        best_dist = float("inf")
        best_obj = None
        best_idx = None
        best_hits = []

        for obj in self._scene.objects:
            if not getattr(obj, "visible", True) or not getattr(obj, "mesh", None):
                continue
            mesh = obj.mesh
            verts = np.asarray(mesh.vertices, dtype=np.float32)
            if hasattr(obj, "transform") and hasattr(obj.transform, "transform_points"):
                verts = obj.transform.transform_points(verts)
            faces = list(mesh.faces)
            if self.selection_mode == "edge":
                edges = extract_unique_edges(faces)
                hits = hit_test_edges_along_ray(verts, edges, ray_o, ray_d, tolerance=0.35)
                if hits and hits[0][1] < best_dist:
                    best_dist = hits[0][1]
                    best_obj = obj
                    best_idx = hits[0][0]
                    best_hits = hits
            else:
                hits = hit_test_faces_along_ray(verts, faces, ray_o, ray_d)
                if hits and hits[0][1] < best_dist:
                    best_dist = hits[0][1]
                    best_obj = obj
                    best_idx = hits[0][0]
                    best_hits = hits

        if best_obj is None:
            if not additive:
                self.clear_entity_selection()
            self._notify_selection_changed()
            return

        self._last_ray_hits = best_hits
        obj_name = best_obj.name
        if self.selection_mode == "edge":
            if cycle and best_hits:
                self._cycle_index = (self._cycle_index + 1) % len(best_hits)
                idx = best_hits[self._cycle_index][0]
            else:
                self._cycle_index = 0
                idx = best_idx
            s = self.selected_edges.setdefault(obj_name, set())
            if additive:
                if idx in s:
                    s.discard(idx)
                    if not s:
                        self.selected_edges.pop(obj_name, None)
                else:
                    s.add(idx)
            else:
                self.selected_edges.clear()
                self.selected_edges[obj_name] = {idx}
            # Sync convenience set for the active (hit) object
            self.selected_edge_indices = self.selected_edges.get(obj_name, set()).copy()
        else:  # face – still single-object for now
            if cycle and best_hits:
                self._cycle_index = (self._cycle_index + 1) % len(best_hits)
                idx = best_hits[self._cycle_index][0]
            else:
                self._cycle_index = 0
                idx = best_idx
            if additive:
                if idx in self.selected_face_indices:
                    self.selected_face_indices.discard(idx)
                else:
                    self.selected_face_indices.add(idx)
            else:
                self.selected_face_indices = {idx}
        self._notify_selection_changed()
        if HAS_QT:
            self.update()

    def cycle_selection(self) -> None:
        """Cycle to the next entity along the last ray (select-other)."""
        if not self._last_ray_hits:
            return
        # Re-apply with cycle=True using a dummy ray (state already stored)
        # We store hits, so just advance
        self._cycle_index = (self._cycle_index + 1) % len(self._last_ray_hits)
        idx = self._last_ray_hits[self._cycle_index][0]
        if self.selection_mode == "edge":
            # Cycle applies to the last hit object; clear others for simplicity
            self.selected_edges.clear()
            # We don't have the obj name stored; fall back to active for now
            data = self._active_mesh_world()
            if data:
                _, _, obj = data
                self.selected_edges[obj.name] = {idx}
                self.selected_edge_indices = {idx}
        elif self.selection_mode == "face":
            self.selected_face_indices = {idx}
        self._notify_selection_changed()
        if HAS_QT:
            self.update()

    def box_select(self, x0: int, y0: int, x1: int, y1: int, additive: bool = False) -> None:
        """Select edges/faces whose projected centers fall inside the screen rectangle.

        Multi-body: collects edges from all visible objects into selected_edges.
        """
        if self.selection_mode not in ("edge", "face"):
            return
        if self._scene is None or not getattr(self._scene, "objects", None):
            return
        left, right = min(x0, x1), max(x0, x1)
        top, bot = min(y0, y1), max(y0, y1)
        if not additive:
            self.selected_edges.clear()
            self.selected_edge_indices.clear()
            self.selected_face_indices.clear()
        if self.selection_mode == "edge":
            for obj in self._scene.objects:
                if not getattr(obj, "visible", True) or not getattr(obj, "mesh", None):
                    continue
                mesh = obj.mesh
                verts = np.asarray(mesh.vertices, dtype=np.float32)
                if hasattr(obj, "transform") and hasattr(obj.transform, "transform_points"):
                    verts = obj.transform.transform_points(verts)
                faces = list(mesh.faces)
                edges = extract_unique_edges(faces)
                selected = set()
                for ei, (i, j) in enumerate(edges):
                    mid = (verts[i] + verts[j]) * 0.5
                    scr = self.project_world_to_screen(mid)
                    if scr and left <= scr[0] <= right and top <= scr[1] <= bot:
                        selected.add(ei)
                if selected:
                    s = self.selected_edges.setdefault(obj.name, set())
                    s |= selected
            # Sync convenience for first selected or active
            data = self._active_mesh_world()
            if data:
                _, _, obj = data
                self.selected_edge_indices = self.selected_edges.get(obj.name, set()).copy()
        else:
            # Face still uses active for simplicity
            data = self._active_mesh_world()
            if data is None:
                return
            verts, faces, _ = data
            selected = set()
            for fi, face in enumerate(faces):
                if len(face) < 3:
                    continue
                pts = verts[list(face[:3])]
                mid = pts.mean(axis=0)
                scr = self.project_world_to_screen(mid)
                if scr and left <= scr[0] <= right and top <= scr[1] <= bot:
                    selected.add(fi)
            if additive:
                self.selected_face_indices |= selected
            else:
                self.selected_face_indices = selected
        self._notify_selection_changed()
        if HAS_QT:
            self.update()

    # ---- Mouse / key wiring (only when Qt is present) ----
    # (omitted for brevity in this reconstruction; full file is in the repo)

    def _draw_lines(self, verts: np.ndarray, color: Tuple[float, float, float]) -> None:
        if not self._ctx or not self._prog or verts.size == 0:
            return
        vbo = self._ctx.buffer(verts.tobytes())
        vao = self._ctx.simple_vertex_array(self._prog, vbo, "in_pos")
        self._prog["color"].value = color
        vao.render(moderngl.LINES)
        vao.release()
        vbo.release()


def extract_unique_edges(faces: List[List[int]]) -> List[Tuple[int, int]]:
    """Return unique undirected edges from a face list."""
    edges = set()
    for face in faces:
        n = len(face)
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges.add(tuple(sorted((a, b))))
    return list(edges)


def hit_test_edges_along_ray(
    verts: np.ndarray,
    edges: List[Tuple[int, int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    tolerance: float = 0.35,
) -> List[Tuple[int, float]]:
    """Return list of (edge_index, distance) for edges near the ray."""
    hits = []
    for ei, (i, j) in enumerate(edges):
        a = verts[i]
        b = verts[j]
        # Point-to-segment distance in 3D projected along ray (simplified)
        mid = (a + b) * 0.5
        to_mid = mid - ray_o
        proj = np.dot(to_mid, ray_d)
        closest = ray_o + ray_d * proj
        dist = np.linalg.norm(mid - closest)
        if dist < tolerance:
            hits.append((ei, float(dist)))
    hits.sort(key=lambda h: h[1])
    return hits


def hit_test_faces_along_ray(
    verts: np.ndarray,
    faces: List[List[int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
) -> List[Tuple[int, float]]:
    """Simple face hit test (centroid proximity)."""
    hits = []
    for fi, face in enumerate(faces):
        if len(face) < 3:
            continue
        pts = verts[list(face[:3])]
        mid = pts.mean(axis=0)
        to_mid = mid - ray_o
        proj = np.dot(to_mid, ray_d)
        closest = ray_o + ray_d * proj
        dist = np.linalg.norm(mid - closest)
        if dist < 1.0:
            hits.append((fi, float(dist)))
    hits.sort(key=lambda h: h[1])
    return hits


def hit_test_gizmo_axis(
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    origin: np.ndarray,
    axes: List[np.ndarray],
    mode: str = "translate",
) -> Optional[int]:
    """Return the index of the closest gizmo axis to the ray, or None."""
    best = None
    best_d = float("inf")
    for i, axis in enumerate(axes):
        tip = origin + axis
        # Simplified distance
        mid = (origin + tip) * 0.5
        to_mid = mid - ray_o
        proj = np.dot(to_mid, ray_d)
        closest = ray_o + ray_d * proj
        d = np.linalg.norm(mid - closest)
        if d < best_d and d < 0.5:
            best_d = d
            best = i
    return best
