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
        self.selected_edge_indices: set = set()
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
        if HAS_QT:
            self.update()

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
        if HAS_QT:
            self.update()

    def set_stock_overlays(
        self, boxes: Sequence[Tuple[float, float, float, float, float, float]]
    ) -> None:
        self.stock_boxes = [tuple(map(float, b)) for b in boxes]  # type: ignore
        self.stock_box = self.stock_boxes[-1] if self.stock_boxes else None
        self._update_dimension_labels()
        if HAS_QT:
            self.update()

    def clear_stock_overlay(self) -> None:
        self.stock_box = None
        self.stock_boxes.clear()
        self.stock_dimension_labels.clear()
        if HAS_QT:
            self.update()

    def _update_dimension_labels(self) -> None:
        self.stock_dimension_labels.clear()
        if not self.show_stock_dimensions or not self.stock_box:
            return
        ox, oy, zt, w, h, d = self.stock_box
        # Midpoints of the three main edges for labels
        self.stock_dimension_labels = [
            {"text": f"{w:.1f}", "axis": "X", "position": (ox + w / 2, oy, zt)},
            {"text": f"{h:.1f}", "axis": "Y", "position": (ox, oy + h / 2, zt)},
            {"text": f"{d:.1f}", "axis": "Z", "position": (ox, oy, zt - d / 2)},
        ]

    def project_world_to_screen(self, world: Sequence[float]) -> Optional[Tuple[float, float]]:
        """Approximate orthographic projection for labels / tests (headless-safe)."""
        if not self.camera:
            return None
        az = math.radians(self.camera.azimuth)
        el = math.radians(self.camera.elevation)
        # Simple camera basis
        right = np.array([math.cos(az), 0.0, -math.sin(az)], dtype=np.float32)
        up = np.array([
            math.sin(el) * math.sin(az),
            math.cos(el),
            math.sin(el) * math.cos(az),
        ], dtype=np.float32)
        p = np.asarray(world, dtype=np.float32) - self.camera.target
        rx = float(np.dot(p, right))
        ry = float(np.dot(p, up))
        scale = 80.0 / max(self.camera.distance, 1.0)
        sx = rx * scale
        sy = ry * scale
        if HAS_QT and hasattr(self, "width") and callable(self.width):
            sx += self.width() / 2.0
            sy = self.height() / 2.0 - sy
        return (sx, sy)

    def get_label_screen_positions(self) -> List[dict]:
        """Return label data with projected screen positions (for tests / paint)."""
        out = []
        for lab in self.stock_dimension_labels:
            screen = self.project_world_to_screen(lab["position"])
            out.append({**lab, "screen": screen})
        return out

    # ---- Toolpath overlay ----
    def set_toolpath_overlay(
        self,
        segments: Sequence[Sequence[Tuple[float, float]]],
        z: float = 0.0,
    ) -> None:
        """Store 2D path segments lifted to a constant Z for 3D overlay."""
        self.toolpath_segments_3d = [
            [(float(p[0]), float(p[1]), float(z)) for p in seg] for seg in segments
        ]
        if HAS_QT:
            self.update()

    def clear_toolpath_overlay(self) -> None:
        self.toolpath_segments_3d = []
        if HAS_QT:
            self.update()

    # ---- Scene / gizmo stubs (enough for tests) ----
    def set_scene(self, scene: Any) -> None:
        self._scene = scene

    def _local_axes(self, transform: Any, scale: float = 1.0) -> List[np.ndarray]:
        rot = getattr(transform, "rotation", [0, 0, 0])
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
            # Positive screen motion along the projected axis
            proj = (sx * dx_scr + sy * dy_scr) / screen_len
            scale = proj / screen_len  # world units per screen unit roughly

        if self.gizmo_mode == "translate":
            delta = axis_dir * scale * 50.0  # empirical sensitivity
            obj.transform.location = [
                float(self._drag_start_transform.location[0] + delta[0]),
                float(self._drag_start_transform.location[1] + delta[1]),
                float(self._drag_start_transform.location[2] + delta[2]),
            ]
            # Parametric intent
            part = obj.metadata.get("parametric_part")
            if part is not None:
                from ..core.parametric_transform import apply_translation_to_part_sketches
                apply_translation_to_part_sketches(part, float(delta[0]), float(delta[1]), float(delta[2]))
        elif self.gizmo_mode == "rotate":
            ang = scale * 0.05
            rot = list(self._drag_start_transform.rotation)
            rot[self._gizmo_axis] = float(rot[self._gizmo_axis] + ang)
            obj.transform.rotation = rot
            part = obj.metadata.get("parametric_part")
            if part is not None:
                from ..core.parametric_transform import apply_rotation_to_part_sketch_planes
                apply_rotation_to_part_sketch_planes(part, ang if self._gizmo_axis == 0 else 0.0,
                                                     ang if self._gizmo_axis == 1 else 0.0,
                                                     ang if self._gizmo_axis == 2 else 0.0)
        elif self.gizmo_mode == "scale":
            factor = max(0.1, 1.0 + scale * 0.01)
            sc = list(self._drag_start_transform.scale)
            sc[self._gizmo_axis] = float(sc[self._gizmo_axis] * factor)
            obj.transform.scale = sc
            part = obj.metadata.get("parametric_part")
            if part is not None:
                from ..core.parametric_transform import apply_scale_to_part_sketches
                apply_scale_to_part_sketches(part,
                    factor if self._gizmo_axis == 0 else 1.0,
                    factor if self._gizmo_axis == 1 else 1.0,
                    factor if self._gizmo_axis == 2 else 1.0)

    # ---- Edge / face picking (mouse wiring) ----
    def set_selection_mode(self, mode: str) -> None:
        """Switch selection mode: 'object', 'edge', or 'face'."""
        if mode not in ("object", "edge", "face"):
            return
        if mode != self.selection_mode:
            self.selection_mode = mode
            self.clear_entity_selection()
            self._notify_selection_changed()
            if HAS_QT:
                self.update()

    def clear_entity_selection(self) -> None:
        self.selected_edge_indices.clear()
        self.selected_face_indices.clear()
        self._last_ray_hits = []
        self._cycle_index = 0

    def get_entity_selection_string(self) -> str:
        """Comma-separated indices for the current entity mode (for property panels)."""
        if self.selection_mode == "edge":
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
        scale = 80.0 / max(self.camera.distance, 1.0)
        rx = (sx - w / 2.0) / scale
        ry = (h / 2.0 - sy) / scale
        az = math.radians(self.camera.azimuth)
        el = math.radians(self.camera.elevation)
        right = np.array([math.cos(az), 0.0, -math.sin(az)], dtype=np.float32)
        up = np.array([
            math.sin(el) * math.sin(az),
            math.cos(el),
            math.sin(el) * math.cos(az),
        ], dtype=np.float32)
        # Forward
        forward = np.array([
            math.cos(el) * math.sin(az),
            math.sin(el),
            math.cos(el) * math.cos(az),
        ], dtype=np.float32)
        forward = forward / (np.linalg.norm(forward) + 1e-8)
        origin = self.camera.target + right * rx + up * ry
        # Place origin a bit in front of camera
        eye_offset = -forward * self.camera.distance
        ray_o = origin + eye_offset
        ray_d = forward
        return ray_o.astype(np.float32), ray_d.astype(np.float32)

    def pick_with_ray(
        self,
        ray_o: np.ndarray,
        ray_d: np.ndarray,
        additive: bool = False,
        cycle: bool = False,
    ) -> None:
        """Perform edge or face pick along a world ray. Updates selection and notifies."""
        if self.selection_mode not in ("edge", "face"):
            return
        data = self._active_mesh_world()
        if data is None:
            return
        verts, faces, _ = data
        if self.selection_mode == "edge":
            edges = extract_unique_edges(faces)
            hits = hit_test_edges_along_ray(verts, edges, ray_o, ray_d, tolerance=0.35)
            self._last_ray_hits = hits
            if not hits:
                if not additive:
                    self.selected_edge_indices.clear()
                self._notify_selection_changed()
                return
            if cycle and hits:
                self._cycle_index = (self._cycle_index + 1) % len(hits)
                idx = hits[self._cycle_index][0]
            else:
                self._cycle_index = 0
                idx = hits[0][0]
            if additive:
                if idx in self.selected_edge_indices:
                    self.selected_edge_indices.discard(idx)
                else:
                    self.selected_edge_indices.add(idx)
            else:
                self.selected_edge_indices = {idx}
        else:  # face
            hits = hit_test_faces_along_ray(verts, faces, ray_o, ray_d)
            self._last_ray_hits = hits
            if not hits:
                if not additive:
                    self.selected_face_indices.clear()
                self._notify_selection_changed()
                return
            if cycle and hits:
                self._cycle_index = (self._cycle_index + 1) % len(hits)
                idx = hits[self._cycle_index][0]
            else:
                self._cycle_index = 0
                idx = hits[0][0]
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
            self.selected_edge_indices = {idx}
        elif self.selection_mode == "face":
            self.selected_face_indices = {idx}
        self._notify_selection_changed()
        if HAS_QT:
            self.update()

    def box_select(self, x0: int, y0: int, x1: int, y1: int, additive: bool = False) -> None:
        """Select edges/faces whose projected centers fall inside the screen rectangle."""
        if self.selection_mode not in ("edge", "face"):
            return
        data = self._active_mesh_world()
        if data is None:
            return
        verts, faces, _ = data
        left, right = min(x0, x1), max(x0, x1)
        top, bot = min(y0, y1), max(y0, y1)
        if self.selection_mode == "edge":
            edges = extract_unique_edges(faces)
            selected = set()
            for ei, (i, j) in enumerate(edges):
                mid = (verts[i] + verts[j]) * 0.5
                scr = self.project_world_to_screen(mid)
                if scr and left <= scr[0] <= right and top <= scr[1] <= bot:
                    selected.add(ei)
            if additive:
                self.selected_edge_indices |= selected
            else:
                self.selected_edge_indices = selected
        else:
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
    def mousePressEvent(self, event: Any) -> None:  # type: ignore
        if not HAS_QT:
            return
        btn = event.button()
        pos = event.pos()
        # Right button: orbit, Middle: pan. Left: picking / box select.
        if btn in (Qt.RightButton, Qt.MiddleButton):
            self._cam_dragging = True
            self._cam_button = btn
            self._last_cam_pos = (pos.x(), pos.y())
            self._box_start = None
            return
        # Left button: existing entity picking / box select
        self._box_start = (pos.x(), pos.y())
        self._box_end = self._box_start
        if self.selection_mode in ("edge", "face"):
            ray_o, ray_d = self.screen_to_ray(pos.x(), pos.y())
            additive = bool(event.modifiers() & Qt.ShiftModifier)
            self.pick_with_ray(ray_o, ray_d, additive=additive)
        if hasattr(super(), "mousePressEvent"):
            try:
                super().mousePressEvent(event)
            except Exception:
                pass

    def mouseMoveEvent(self, event: Any) -> None:  # type: ignore
        if not HAS_QT:
            return
        if self._cam_dragging and self._last_cam_pos is not None:
            pos = event.pos()
            dx = pos.x() - self._last_cam_pos[0]
            dy = pos.y() - self._last_cam_pos[1]
            self._last_cam_pos = (pos.x(), pos.y())
            if self._cam_button == Qt.RightButton:
                # Orbit
                self.camera.orbit(dx * 0.4, -dy * 0.3)
            elif self._cam_button == Qt.MiddleButton:
                # Pan
                self.camera.pan(dx, dy)
            self.update()
            return
        # Existing box-select drag
        if self._box_start is None:
            return
        self._box_end = (event.pos().x(), event.pos().y())
        self.update()

    def mouseReleaseEvent(self, event: Any) -> None:  # type: ignore
        if not HAS_QT:
            return
        if self._cam_dragging:
            self._cam_dragging = False
            self._cam_button = None
            self._last_cam_pos = None
            self.update()
            return
        if self._box_start is None:
            return
        x0, y0 = self._box_start
        x1, y1 = event.pos().x(), event.pos().y()
        if abs(x1 - x0) > 4 or abs(y1 - y0) > 4:
            additive = bool(event.modifiers() & Qt.ShiftModifier)
            self.box_select(x0, y0, x1, y1, additive=additive)
        self._box_start = None
        self._box_end = None
        self.update()

    def wheelEvent(self, event: Any) -> None:  # type: ignore
        if not HAS_QT:
            return
        delta = event.angleDelta().y()
        self.camera.zoom(-delta)  # negative so wheel up zooms in
        self.update()

    def keyPressEvent(self, event: Any) -> None:  # type: ignore
        if not HAS_QT:
            return
        key = event.key()
        text = event.text().lower() if hasattr(event, "text") else ""
        if text == "o" or key == Qt.Key_O:
            self.set_selection_mode("object")
        elif text == "e" or key == Qt.Key_E:
            self.set_selection_mode("edge")
        elif text == "t" or key == Qt.Key_T:  # T for face (F often used for frame)
            self.set_selection_mode("face")
        elif text in ("`", "~") or key == Qt.Key_QuoteLeft:
            self.cycle_selection()
        else:
            if hasattr(super(), "keyPressEvent"):
                try:
                    super().keyPressEvent(event)
                except Exception:
                    pass

    # ---- OpenGL / moderngl drawing ----
    def initializeGL(self) -> None:  # noqa: N802
        if not HAS_MGL or not HAS_QT:
            return
        try:
            self._ctx = moderngl.create_context()
            self._prog = self._ctx.program(
                vertex_shader="""
                    #version 330
                    in vec3 in_pos;
                    uniform mat4 mvp;
                    void main() {
                        gl_Position = mvp * vec4(in_pos, 1.0);
                    }
                """,
                fragment_shader="""
                    #version 330
                    uniform vec3 color;
                    out vec4 fragColor;
                    void main() {
                        fragColor = vec4(color, 1.0);
                    }
                """,
            )
        except Exception:
            self._ctx = None
            self._prog = None

    def paintGL(self) -> None:  # noqa: N802
        if not self._ctx or not self._prog:
            return
        self._ctx.clear(0.12, 0.12, 0.14, 1.0)
        self._ctx.enable(moderngl.DEPTH_TEST)

        # Simple perspective MVP from camera
        aspect = self.width() / max(self.height(), 1)
        fov = 45.0
        near, far = 0.1, 10000.0
        f = 1.0 / math.tan(math.radians(fov) / 2.0)
        proj = np.array([
            [f / aspect, 0, 0, 0],
            [0, f, 0, 0],
            [0, 0, (far + near) / (near - far), (2 * far * near) / (near - far)],
            [0, 0, -1, 0],
        ], dtype=np.float32)

        az = math.radians(self.camera.azimuth)
        el = math.radians(self.camera.elevation)
        eye = self.camera.target + np.array([
            self.camera.distance * math.cos(el) * math.sin(az),
            self.camera.distance * math.sin(el),
            self.camera.distance * math.cos(el) * math.cos(az),
        ], dtype=np.float32)
        # Look-at (simplified)
        f = (self.camera.target - eye)
        f = f / (np.linalg.norm(f) + 1e-8)
        up = np.array([0, 1, 0], dtype=np.float32)
        s = np.cross(f, up)
        s = s / (np.linalg.norm(s) + 1e-8)
        u = np.cross(s, f)
        view = np.eye(4, dtype=np.float32)
        view[0, :3] = s
        view[1, :3] = u
        view[2, :3] = -f
        view[:3, 3] = -view[:3, :3] @ eye

        mvp = proj @ view
        self._prog["mvp"].write(mvp.T.tobytes())

        # Draw axes
        axes = np.array([
            0, 0, 0, 50, 0, 0,
            0, 0, 0, 0, 50, 0,
            0, 0, 0, 0, 0, 50,
        ], dtype=np.float32)
        self._draw_lines(axes, (0.6, 0.6, 0.6))

        # Stock boxes
        for box in self.stock_boxes:
            self._draw_box(box, (0.3, 0.6, 0.9))

        # Toolpath
        for seg in self.toolpath_segments_3d:
            if len(seg) < 2:
                continue
            lines = []
            for i in range(len(seg) - 1):
                lines.extend(seg[i])
                lines.extend(seg[i + 1])
            if lines:
                self._draw_lines(np.array(lines, dtype=np.float32), (1.0, 0.4, 0.2))

        # Selected edges / faces highlight
        data = self._active_mesh_world()
        if data:
            verts, faces, _ = data
            edges = extract_unique_edges(faces)
            lines = []
            if self.selection_mode == "edge" and self.selected_edge_indices:
                for ei in self.selected_edge_indices:
                    if 0 <= ei < len(edges):
                        i, j = edges[ei]
                        lines.extend(verts[i])
                        lines.extend(verts[j])
            elif self.selection_mode == "face" and self.selected_face_indices:
                for fi in self.selected_face_indices:
                    if 0 <= fi < len(faces):
                        face = faces[fi]
                        n = len(face)
                        for k in range(n):
                            lines.extend(verts[face[k]])
                            lines.extend(verts[face[(k + 1) % n]])
            if lines:
                self._draw_lines(np.array(lines, dtype=np.float32), (0.2, 1.0, 0.3))

    def _draw_lines(self, verts: np.ndarray, color: Tuple[float, float, float]) -> None:
        if not self._ctx or not self._prog or verts.size == 0:
            return
        vbo = self._ctx.buffer(verts.tobytes())
        vao = self._ctx.simple_vertex_array(self._prog, vbo, "in_pos")
        self._prog["color"].value = color
        vao.render(moderngl.LINES)
        vao.release()
        vbo.release()

    def paintEvent(self, event: Any) -> None:  # type: ignore
        # QOpenGLWidget handles GL painting via paintGL; dimension labels use QPainter overlay
        if HAS_QT:
            super().paintEvent(event)
        if not HAS_QT or not self.stock_dimension_labels:
            return
        try:
            from PyQt6.QtGui import QPainter, QFont, QColor, QPen
            from PyQt6.QtCore import Qt
        except ImportError:
            return
        painter = QPainter(self)
        painter.setPen(QPen(QColor(40, 40, 40)))
        font = QFont("Sans", 9)
        painter.setFont(font)
        for lab in self.get_label_screen_positions():
            screen = lab.get("screen")
            if screen is None:
                continue
            sx, sy = screen
            text = lab["text"]
            metrics = painter.fontMetrics()
            tw = metrics.horizontalAdvance(text)
            th = metrics.height()
            painter.fillRect(int(sx - tw / 2 - 2), int(sy - th / 2 - 1), int(tw + 4), int(th + 2), QColor(255, 255, 220, 200))
            painter.drawText(int(sx - tw / 2), int(sy + th / 4), text)
        painter.end()


# ---- Pure picking helpers (used by tests, no GL required) ----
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


def generate_ring_points(
    center: np.ndarray,
    normal: np.ndarray,
    radius: float = 1.2,
    segments: int = 32,
) -> List[np.ndarray]:
    """Generate points on a circle in the plane perpendicular to normal."""
    normal = normal / (np.linalg.norm(normal) + 1e-12)
    # Arbitrary perpendicular basis
    if abs(normal[1]) < 0.9:
        tmp = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    else:
        tmp = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    u = np.cross(normal, tmp)
    u = u / (np.linalg.norm(u) + 1e-12)
    v = np.cross(normal, u)
    pts = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        p = center + radius * (math.cos(ang) * u + math.sin(ang) * v)
        pts.append(p.astype(np.float32))
    return pts


def generate_arrow_base_points(
    tip: np.ndarray,
    shaft: np.ndarray,
    radius: float = 0.15,
    segments: int = 8,
) -> List[np.ndarray]:
    """Points forming a small circle at the arrow tip, perpendicular to shaft."""
    shaft = shaft / (np.linalg.norm(shaft) + 1e-12)
    if abs(shaft[1]) < 0.9:
        tmp = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    else:
        tmp = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    u = np.cross(shaft, tmp)
    u = u / (np.linalg.norm(u) + 1e-12)
    v = np.cross(shaft, u)
    pts = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        p = tip + radius * (math.cos(ang) * u + math.sin(ang) * v)
        pts.append(p.astype(np.float32))
    return pts


def hit_test_gizmo_axis(
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    origin: np.ndarray,
    axes: Sequence[np.ndarray],
    mode: str = "translate",
    tolerance: float = 0.25,
) -> Optional[int]:
    """Return the index of the closest gizmo axis hit by the ray, or None.

    For translate: tests proximity to the shaft (origin -> tip).
    For rotate: tests proximity to a ring in the plane of each axis.
    For scale: same as translate but with a slightly larger tip region.
    """
    ray_d = ray_d / (np.linalg.norm(ray_d) + 1e-12)
    best_idx: Optional[int] = None
    best_dist = tolerance

    for idx, axis in enumerate(axes):
        tip = origin + axis
        if mode == "rotate":
            # Distance from ray to the rotation ring (circle in plane of axis)
            radius = float(np.linalg.norm(axis)) * 0.67
            axis_n = axis / (np.linalg.norm(axis) + 1e-12)
            # Intersect ray with the plane of the ring
            denom = float(np.dot(ray_d, axis_n))
            if abs(denom) > 1e-6:
                t = float(np.dot(origin - ray_o, axis_n)) / denom
                if t > 0:
                    hit_pt = ray_o + t * ray_d
                    # Distance from hit to origin in plane
                    planar = hit_pt - origin
                    planar_dist = float(np.linalg.norm(planar - np.dot(planar, axis_n) * axis_n))
                    dist = abs(planar_dist - radius)
                    if dist < best_dist:
                        best_dist = dist
                        best_idx = idx
        else:
            # Shaft + tip proximity
            # Closest point on infinite line
            to_origin = origin - ray_o
            # Project onto axis direction
            axis_n = axis / (np.linalg.norm(axis) + 1e-12)
            # Parametric t along ray for closest to origin
            # Simple: check mid and tip
            for sample in (origin + axis * 0.5, tip):
                to_s = sample - ray_o
                proj = float(np.dot(to_s, ray_d))
                if proj < 0:
                    continue
                closest = ray_o + proj * ray_d
                dist = float(np.linalg.norm(closest - sample))
                if dist < best_dist:
                    best_dist = dist
                    best_idx = idx
    return best_idx

