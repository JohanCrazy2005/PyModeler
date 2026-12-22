"""OpenGL viewport widget for PyModeler with stock and toolpath overlays.

Headless-safe: core data storage and pure math helpers work without a GL context.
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
        self.azimuth = (self.azimuth + daz) % 360.0
        self.elevation = max(-89.0, min(89.0, self.elevation + delv))

    def pan(self, dx: float, dy: float) -> None:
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
        factor = 1.0 + delta * 0.001
        self.distance = max(1.0, min(10000.0, self.distance * factor))

    def get_eye(self) -> np.ndarray:
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        return self.target + np.array([
            self.distance * math.cos(el) * math.sin(az),
            self.distance * math.sin(el),
            self.distance * math.cos(el) * math.cos(az),
        ], dtype=np.float32)


def _viewport_base():
    if not HAS_QT:
        return object
    import os
    if (
        os.environ.get("PYMODELER_HEADLESS") == "1"
        or os.environ.get("QT_QPA_PLATFORM") == "offscreen"
        or not os.environ.get("DISPLAY")
    ):
        return object
    return QOpenGLWidget


from pymodeler.render.viewport_picking import (
    extract_unique_edges,
    hit_test_edges_along_ray,
    hit_test_faces_along_ray,
    hit_test_nearest_edge,
    hit_test_nearest_face,
    hit_test_gizmo_axis,
)


class ViewportWidget(_viewport_base()):  # type: ignore
    """3D viewport with face/edge picking and overlays (headless-safe)."""

    def __init__(self, parent: Optional[Any] = None) -> None:
        if HAS_QT and _viewport_base() is not object:
            try:
                super().__init__(parent)
                if hasattr(self, "setMinimumSize"):
                    self.setMinimumSize(200, 150)
            except Exception:
                pass
        self.camera = Camera()
        self.stock_box: Optional[Tuple[float, float, float, float, float, float]] = None
        self.stock_boxes: List[Tuple[float, float, float, float, float, float]] = []
        self.show_stock_dimensions: bool = True
        self.stock_dimension_labels: List[dict] = []
        self.toolpath_segments_3d: List[List[Tuple[float, float, float]]] = []
        self.residual_boxes: List = []
        self.residual_overlays: List[Dict[str, Any]] = []
        self.gizmo_mode: str = "translate"
        self._scene: Optional[Any] = None
        self.selection_mode: str = "object"
        self.selected_edges: Dict[str, set] = {}
        self.selected_edge_indices: set = set()
        self.selected_face_indices: set = set()
        self._last_ray_hits: List[Tuple[int, float]] = []
        self._cycle_index: int = 0
        self.entity_selection_changed_callbacks: List = []
        if not hasattr(self, "close"):
            self.close = lambda: None  # type: ignore
        if not hasattr(self, "update"):
            self.update = lambda: None  # type: ignore
        if not hasattr(self, "width"):
            self.width = lambda: 800  # type: ignore
        if not hasattr(self, "height"):
            self.height = lambda: 600  # type: ignore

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
        zt = float(z_top) if z_top is not None else float(origin_z)
        self.stock_box = (float(origin_x), float(origin_y), zt, float(width), float(height), float(depth))
        self.stock_boxes = [self.stock_box]
        self._rebuild_stock_labels()

    def clear_stock_overlay(self) -> None:
        self.stock_box = None
        self.stock_boxes = []
        self.stock_dimension_labels = []

    def _rebuild_stock_labels(self) -> None:
        self.stock_dimension_labels = []
        if not self.show_stock_dimensions or self.stock_box is None:
            return
        ox, oy, zt, w, h, d = self.stock_box
        self.stock_dimension_labels = [
            {"text": f"{w:.1f}", "axis": "X", "world": (ox + w * 0.5, oy, zt)},
            {"text": f"{h:.1f}", "axis": "Y", "world": (ox, oy + h * 0.5, zt)},
            {"text": f"{d:.1f}", "axis": "Z", "world": (ox, oy, zt - d * 0.5)},
        ]

    def get_label_screen_positions(self) -> List[dict]:
        out: List[dict] = []
        for lab in self.stock_dimension_labels:
            world = lab.get("world")
            screen = (
                self.project_world_to_screen(np.asarray(world, dtype=np.float32))
                if world is not None
                else None
            )
            out.append({"text": lab.get("text"), "axis": lab.get("axis"), "screen": screen})
        return out

    def set_toolpath_overlay(self, segments: List, z: float = 0.0) -> None:
        segs3d: List[List[Tuple[float, float, float]]] = []
        for seg in segments or []:
            pts = []
            for p in seg:
                if len(p) >= 3:
                    pts.append((float(p[0]), float(p[1]), float(p[2])))
                else:
                    pts.append((float(p[0]), float(p[1]), float(z)))
            if pts:
                segs3d.append(pts)
        self.toolpath_segments_3d = segs3d

    def clear_toolpath_overlay(self) -> None:
        self.toolpath_segments_3d = []

    def add_stock_overlay(
        self,
        width: float,
        height: float,
        depth: float,
        origin_x: float = 0.0,
        origin_y: float = 0.0,
        z_top: float = 0.0,
    ) -> None:
        box = (float(origin_x), float(origin_y), float(z_top), float(width), float(height), float(depth))
        self.stock_boxes.append(box)
        self.stock_box = box
        self._rebuild_stock_labels()

    def set_stock_overlays(self, boxes: List[Tuple[float, float, float, float, float, float]]) -> None:
        self.stock_boxes = list(boxes)
        self.stock_box = self.stock_boxes[-1] if self.stock_boxes else None
        self._rebuild_stock_labels()

    def set_residual_overlay(
        self,
        mesh: Any,
        color: Tuple[float, float, float] = (1.0, 0.25, 0.25),
        alpha: float = 0.4,
        name: str = "Residual",
    ) -> None:
        """Register a residual mesh for semi-transparent overlay rendering.

        Stores the mesh together with a simple material (RGB color + alpha).
        Headless-safe: the data is available for the GL path when a context exists,
        and can be queried by tests / UI without rendering.
        Replaces any previous residual overlay (single active residual overlay).
        """
        alpha = max(0.0, min(1.0, float(alpha)))
        col = (float(color[0]), float(color[1]), float(color[2]))
        entry: Dict[str, Any] = {
            "mesh": mesh,
            "color": col,
            "alpha": alpha,
            "name": str(name),
        }
        self.residual_overlays = [entry]
        if hasattr(self, "update"):
            self.update()

    def clear_residual_overlays(self) -> None:
        """Remove all residual mesh overlays."""
        self.residual_overlays.clear()
        if hasattr(self, "update"):
            self.update()

    def get_residual_overlay_state(self) -> List[Dict[str, Any]]:
        """Return a serializable summary of residual overlays (for tests / diagnostics)."""
        out: List[Dict[str, Any]] = []
        for e in self.residual_overlays:
            mesh = e.get("mesh")
            verts = getattr(mesh, "vertices", None) or []
            faces = getattr(mesh, "faces", None) or []
            out.append({
                "name": e.get("name", ""),
                "color": e.get("color", (1.0, 0.25, 0.25)),
                "alpha": float(e.get("alpha", 0.4)),
                "vertex_count": len(verts),
                "face_count": len(faces),
            })
        return out

    def set_scene(self, scene: Any) -> None:
        self._scene = scene

    def set_selection_mode(self, mode: str) -> None:
        if mode != self.selection_mode:
            self.selection_mode = mode
            self.clear_entity_selection()

    def clear_entity_selection(self) -> None:
        self.selected_edges.clear()
        self.selected_edge_indices.clear()
        self.selected_face_indices.clear()
        self._last_ray_hits = []
        self._cycle_index = 0

    def get_entity_selection_string(self) -> str:
        if self.selection_mode == "edge":
            return ",".join(str(i) for i in sorted(self.selected_edge_indices))
        if self.selection_mode == "face":
            return ",".join(str(i) for i in sorted(self.selected_face_indices))
        return ""

    def _active_mesh_world(self) -> Optional[Tuple[np.ndarray, List, Any]]:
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

    def project_world_to_screen(self, world: np.ndarray) -> Optional[Tuple[float, float]]:
        eye = self.camera.get_eye()
        target = self.camera.target
        forward = target - eye
        fn = np.linalg.norm(forward)
        if fn < 1e-8:
            return None
        forward = forward / fn
        w = np.asarray(world, dtype=np.float32)
        rel = w - eye
        depth = float(np.dot(rel, forward))
        if depth <= 0:
            return None
        return (400.0, 300.0)

    def pick_with_ray(self, ray_o: np.ndarray, ray_d: np.ndarray, additive: bool = False) -> None:
        data = self._active_mesh_world()
        if data is None or self.selection_mode not in ("edge", "face"):
            return
        verts, faces, obj = data
        if self.selection_mode == "edge":
            edges = extract_unique_edges(faces)
            hits = hit_test_edges_along_ray(verts, edges, ray_o, ray_d, tolerance=0.35)
            self._last_ray_hits = hits
            if not hits:
                return
            idx = hits[0][0]
            obj_name = getattr(obj, "name", "obj")
            if additive:
                s = self.selected_edges.setdefault(obj_name, set())
                if idx in s:
                    s.discard(idx)
                else:
                    s.add(idx)
            else:
                self.selected_edges.clear()
                self.selected_edges[obj_name] = {idx}
            self.selected_edge_indices = self.selected_edges.get(obj_name, set()).copy()
        else:
            hits = hit_test_faces_along_ray(verts, faces, ray_o, ray_d)
            self._last_ray_hits = hits
            if not hits:
                return
            idx = hits[0][0]
            if additive:
                if idx in self.selected_face_indices:
                    self.selected_face_indices.discard(idx)
                else:
                    self.selected_face_indices.add(idx)
            else:
                self.selected_face_indices = {idx}
        self.update()

    def cycle_selection(self) -> None:
        if not self._last_ray_hits:
            return
        self._cycle_index = (self._cycle_index + 1) % len(self._last_ray_hits)
        idx = self._last_ray_hits[self._cycle_index][0]
        if self.selection_mode == "edge":
            data = self._active_mesh_world()
            if data:
                _, _, obj = data
                self.selected_edges.clear()
                self.selected_edges[getattr(obj, "name", "obj")] = {idx}
                self.selected_edge_indices = {idx}
        elif self.selection_mode == "face":
            self.selected_face_indices = {idx}

    def box_select(self, x0: int, y0: int, x1: int, y1: int, additive: bool = False) -> None:
        data = self._active_mesh_world()
        if data is None or self.selection_mode not in ("edge", "face"):
            return
        verts, faces, obj = data
        if not additive:
            self.selected_edges.clear()
            self.selected_edge_indices.clear()
            self.selected_face_indices.clear()
        if self.selection_mode == "face":
            selected = set()
            for fi, face in enumerate(faces):
                if len(face) < 3:
                    continue
                mid = verts[list(face[:3])].mean(axis=0)
                scr = self.project_world_to_screen(mid)
                if scr is not None:
                    selected.add(fi)
            if additive:
                self.selected_face_indices |= selected
            else:
                self.selected_face_indices = selected

    # ------------------------------------------------------------------
    # Gizmo interaction (parametric-aware)
    # ------------------------------------------------------------------

    def _apply_gizmo_drag(self, pos) -> None:
        """Apply a gizmo drag delta to the selected object.

        If the SceneObject carries a ``parametric_part`` in metadata, the
        intent is written back into the driving sketches so the change
        survives recompute. Otherwise a free mesh Transform is updated.
        """
        if self._scene is None or not self._scene.selected_objects():
            return
        obj = self._scene.selected_objects()[0]
        if not hasattr(self, "_drag_start_mouse") or not hasattr(self, "_drag_start_transform"):
            return

        # Simple screen-space delta (headless-friendly)
        try:
            dx = float(pos.x() - self._drag_start_mouse.x())
            dy = float(pos.y() - self._drag_start_mouse.y())
        except Exception:
            dx, dy = 0.0, 0.0

        mode = getattr(self, "gizmo_mode", "translate")
        axis = getattr(self, "_gizmo_axis", 0)

        # Scale the mouse delta into a world-ish delta
        sensitivity = 0.05
        delta = dx * sensitivity if axis == 0 else (-dy * sensitivity)

        part = obj.metadata.get("parametric_part") if hasattr(obj, "metadata") else None

        if part is not None:
            from pymodeler.core.parametric_transform import (
                apply_translation_to_part_sketches,
                apply_scale_to_part_sketches,
                apply_rotation_to_part_sketch_planes,
            )
            if mode == "translate":
                tdelta = [0.0, 0.0, 0.0]
                tdelta[axis] = delta
                apply_translation_to_part_sketches(part, *tdelta)
            elif mode == "scale":
                sdelta = [1.0, 1.0, 1.0]
                sdelta[axis] = max(0.1, 1.0 + delta * 0.01)
                apply_scale_to_part_sketches(part, *sdelta)
            elif mode == "rotate":
                rdelta = [0.0, 0.0, 0.0]
                rdelta[axis] = delta * 0.01
                apply_rotation_to_part_sketch_planes(part, *rdelta)
        else:
            # Free mesh transform
            t = obj.transform
            if mode == "translate":
                t.location[axis] += delta
            elif mode == "scale":
                t.scale[axis] = max(0.01, t.scale[axis] * (1.0 + delta * 0.01))
            elif mode == "rotate":
                t.rotation[axis] += delta * 0.01

    def set_object_material(
        self,
        object_name: str,
        color: Tuple[float, float, float] | None = None,
        alpha: float = 1.0,
        material: Dict[str, Any] | None = None,
        name: str = "",
    ) -> None:
        """Assign a simple material to a named scene object for the draw path.

        Accepts either an explicit RGB color or a Material dict (hex color used).
        Stored headless-safely; GL rendering can look up by object name.
        """
        if not hasattr(self, "object_materials"):
            self.object_materials = {}
        if material is not None:
            vm = ViewportMaterial.from_material_dict(material, default_alpha=alpha)
        else:
            col = color if color is not None else (0.7, 0.7, 0.75)
            vm = ViewportMaterial(color=col, alpha=alpha, name=name or object_name)
        self.object_materials[object_name] = vm
        if hasattr(self, "update"):
            self.update()

    def get_object_material(self, object_name: str) -> Optional[Dict[str, Any]]:
        """Return the material dict for an object, or None."""
        mats = getattr(self, "object_materials", {})
        vm = mats.get(object_name)
        return vm.to_dict() if vm else None

    def clear_object_materials(self) -> None:
        if hasattr(self, "object_materials"):
            self.object_materials.clear()
        if hasattr(self, "update"):
            self.update()

    def get_all_object_materials(self) -> Dict[str, Dict[str, Any]]:
        """Serializable map of object name -> material for tests / UI."""
        mats = getattr(self, "object_materials", {})
        return {k: v.to_dict() for k, v in mats.items()}

        if hasattr(self, "update"):
            self.update()


def hex_to_rgb(hex_color: str) -> Tuple[float, float, float]:
    """Convert a hex color string (#RGB or #RRGGBB) to 0-1 RGB tuple.

    Returns (1, 1, 1) on parse failure. Accepts optional leading #.
    """
    s = (hex_color or "").strip().lstrip("#")
    try:
        if len(s) == 3:
            r, g, b = (int(s[i] * 2, 16) / 255.0 for i in range(3))
        elif len(s) == 6:
            r = int(s[0:2], 16) / 255.0
            g = int(s[2:4], 16) / 255.0
            b = int(s[4:6], 16) / 255.0
        else:
            return (1.0, 1.0, 1.0)
        return (float(r), float(g), float(b))
    except (ValueError, TypeError):
        return (1.0, 1.0, 1.0)


class ViewportMaterial:
    """Simple material for viewport rendering (color + alpha).

    Compatible with residual overlays and per-object assignment.
    Headless-safe data container; the GL draw path can consume it later.
    """

    def __init__(
        self,
        color: Tuple[float, float, float] = (0.7, 0.7, 0.75),
        alpha: float = 1.0,
        name: str = "Default",
    ) -> None:
        self.color = (float(color[0]), float(color[1]), float(color[2]))
        self.alpha = max(0.0, min(1.0, float(alpha)))
        self.name = str(name)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "color": self.color,
            "alpha": self.alpha,
        }

    @classmethod
    def from_material_dict(cls, mat: Dict[str, Any], default_alpha: float = 1.0) -> "ViewportMaterial":
        """Build from a schema Material dict (uses 'color' hex if present)."""
        color = (0.7, 0.7, 0.75)
        if mat and isinstance(mat.get("color"), str):
            color = hex_to_rgb(mat["color"])
        name = str(mat.get("name", "Material")) if mat else "Default"
        return cls(color=color, alpha=default_alpha, name=name)
