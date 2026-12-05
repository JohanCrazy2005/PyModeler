"""OpenGL viewport widget for PyModeler using moderngl + QOpenGLWidget.

Features:
- Orbit / pan / zoom camera
- Ground grid and RGB axes
- Mesh drawing with flat shading or wireframe using full object transforms
- Selection highlighting
- Frame selected / frame all (full scale+rot+loc)
- Click-to-select via raycast against transformed object AABBs
- Transform gizmos (translate with arrowheads / rotate with rings / scale markers) for selected objects
"""

from __future__ import annotations

import math
from typing import Optional, List, Tuple

import numpy as np
try:
    from PyQt6.QtCore import Qt, QPoint, pyqtSignal
    from PyQt6.QtGui import QMouseEvent, QWheelEvent, QKeyEvent
    from PyQt6.QtOpenGLWidgets import QOpenGLWidget
    from PyQt6.QtWidgets import QWidget
    HAS_QT = True
except ImportError:
    HAS_QT = False
    # Stubs so the module can be imported in pure-math tests
    class QOpenGLWidget:  # type: ignore
        pass
    class QWidget:  # type: ignore
        pass
    Qt = type("Qt", (), {"MouseButton": type("MB", (), {"LeftButton": 1}), "Key": type("K", (), {})})()
    QPoint = object
    pyqtSignal = lambda *a, **k: None
    QMouseEvent = object
    QWheelEvent = object
    QKeyEvent = object

try:
    import moderngl
    HAS_MODERNGL = True
except ImportError:
    HAS_MODERNGL = False


def extract_unique_edges(faces: List[List[int]]) -> List[Tuple[int, int]]:
    """Return unique undirected edges from a list of faces (as sorted index pairs)."""
    edges = set()
    for face in faces:
        n = len(face)
        if n < 2:
            continue
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges.add((min(a, b), max(a, b)))
    return sorted(edges)


def generate_ring_points(center: np.ndarray, normal: np.ndarray, radius: float, segments: int = 24) -> List[np.ndarray]:
    """Pure helper: points on a circle in the plane perpendicular to normal."""
    normal = normal / (np.linalg.norm(normal) + 1e-8)
    if abs(normal[1]) < 0.9:
        side = np.cross(normal, np.array([0.0, 1.0, 0.0], dtype=np.float32))
    else:
        side = np.cross(normal, np.array([1.0, 0.0, 0.0], dtype=np.float32))
    side /= np.linalg.norm(side) + 1e-8
    up = np.cross(normal, side)
    up /= np.linalg.norm(up) + 1e-8
    pts = []
    for k in range(segments):
        ang = k * 2 * math.pi / segments
        p = center + (side * math.cos(ang) + up * math.sin(ang)) * radius
        pts.append(p)
    return pts


def generate_arrow_base_points(tip: np.ndarray, shaft_dir: np.ndarray, radius: float = 0.18, segments: int = 4) -> List[np.ndarray]:
    """Pure helper: base points of an arrowhead cone around shaft_dir ending at tip."""
    shaft_dir = shaft_dir / (np.linalg.norm(shaft_dir) + 1e-8)
    if abs(shaft_dir[1]) < 0.9:
        side = np.cross(shaft_dir, np.array([0.0, 1.0, 0.0], dtype=np.float32))
    else:
        side = np.cross(shaft_dir, np.array([1.0, 0.0, 0.0], dtype=np.float32))
    side /= np.linalg.norm(side) + 1e-8
    up = np.cross(shaft_dir, side)
    up /= np.linalg.norm(up) + 1e-8
    shaft = tip - shaft_dir * 0.25
    pts = []
    for k in range(segments):
        ang = k * 2 * math.pi / segments
        p = shaft + (side * math.cos(ang) + up * math.sin(ang)) * radius
        pts.append(p)
    return pts


def hit_test_gizmo_axis(
    ray_origin: np.ndarray,
    ray_dir: np.ndarray,
    gizmo_origin: np.ndarray,
    axes: List[np.ndarray],
    mode: str = "translate",
    tip_radius: float = 0.35,
    ring_radius: float = 1.2,
    ring_tolerance: float = 0.25,
) -> Optional[int]:
    """Pure, headless-safe gizmo hit test.

    Prefers arrowhead tips for translate, rotation rings for rotate,
    and end markers for scale. Falls back to axis shaft proximity.
    Returns axis index 0/1/2 or None.
    """
    ray_dir = ray_dir / (np.linalg.norm(ray_dir) + 1e-8)
    best_idx: Optional[int] = None
    best_score = float("inf")

    for i, axis in enumerate(axes):
        axis_len = np.linalg.norm(axis)
        if axis_len < 1e-6:
            continue
        axis_dir = axis / axis_len
        end = gizmo_origin + axis

        if mode == "translate":
            # Prefer tip (arrowhead)
            tip_dist = _ray_point_distance(ray_origin, ray_dir, end)
            if tip_dist is not None and tip_dist < tip_radius and tip_dist < best_score:
                best_score = tip_dist
                best_idx = i
            # Shaft as fallback
            shaft_dist = _ray_segment_distance(ray_origin, ray_dir, gizmo_origin, end)
            if shaft_dist is not None and shaft_dist < 0.22 and shaft_dist < best_score:
                best_score = shaft_dist
                best_idx = i

        elif mode == "rotate":
            # Ring: intersect ray with plane perpendicular to axis through origin
            normal = axis_dir
            denom = np.dot(ray_dir, normal)
            if abs(denom) > 1e-6:
                t = np.dot(gizmo_origin - ray_origin, normal) / denom
                if t > 0:
                    hit = ray_origin + ray_dir * t
                    dist_from_center = np.linalg.norm(hit - gizmo_origin)
                    ring_err = abs(dist_from_center - ring_radius)
                    if ring_err < ring_tolerance and ring_err < best_score:
                        best_score = ring_err
                        best_idx = i

        else:  # scale
            marker_dist = _ray_point_distance(ray_origin, ray_dir, end)
            if marker_dist is not None and marker_dist < tip_radius and marker_dist < best_score:
                best_score = marker_dist
                best_idx = i

    return best_idx


def _ray_point_distance(ray_o: np.ndarray, ray_d: np.ndarray, point: np.ndarray) -> Optional[float]:
    """Distance from ray to a point (None if behind ray origin)."""
    to_point = point - ray_o
    t = np.dot(to_point, ray_d)
    if t < 0:
        return None
    closest = ray_o + ray_d * t
    return float(np.linalg.norm(closest - point))


def _ray_segment_distance(ray_o: np.ndarray, ray_d: np.ndarray, a: np.ndarray, b: np.ndarray) -> Optional[float]:
    """Approximate closest distance between ray and line segment AB."""
    v = b - a
    w = ray_o - a
    c1 = np.dot(w, v)
    c2 = np.dot(v, v)
    if c2 < 1e-8:
        return _ray_point_distance(ray_o, ray_d, a)
    t_seg = max(0.0, min(1.0, c1 / c2))
    closest_on_seg = a + t_seg * v
    return _ray_point_distance(ray_o, ray_d, closest_on_seg)



def hit_test_nearest_edge(
    vertices: List,
    edges: List[Tuple[int, int]],
    ray_origin: np.ndarray,
    ray_dir: np.ndarray,
    tolerance: float = 0.25,
) -> Optional[int]:
    """Return index into `edges` of the nearest edge to the ray within tolerance.

    Headless-safe. Edges are undirected pairs of vertex indices.
    Returns None if nothing is close enough.
    """
    if len(edges) == 0 or len(vertices) == 0:
        return None
    ray_dir = ray_dir / (np.linalg.norm(ray_dir) + 1e-8)
    verts = np.asarray(vertices, dtype=np.float32)
    best_idx: Optional[int] = None
    best_dist = float("inf")
    for i, (a, b) in enumerate(edges):
        if a >= len(verts) or b >= len(verts):
            continue
        dist = _ray_segment_distance(ray_origin, ray_dir, verts[a], verts[b])
        if dist is not None and dist < tolerance and dist < best_dist:
            best_dist = dist
            best_idx = i
    return best_idx


def hit_test_nearest_face(
    vertices: List,
    faces: List[List[int]],
    ray_origin: np.ndarray,
    ray_dir: np.ndarray,
    max_distance: float = 100.0,
) -> Optional[int]:
    """Return index of the first (nearest) face whose plane the ray hits inside the polygon.

    Uses a simple plane intersection + point-in-triangle test on the first three vertices
    of each face (sufficient for the current quad/tri meshes). Headless-safe.
    """
    if len(faces) == 0 or len(vertices) == 0:
        return None
    ray_dir = ray_dir / (np.linalg.norm(ray_dir) + 1e-8)
    verts = np.asarray(vertices, dtype=np.float32)
    best_idx: Optional[int] = None
    best_t = float("inf")
    for fi, face in enumerate(faces):
        if len(face) < 3:
            continue
        try:
            v0 = verts[face[0]]
            v1 = verts[face[1]]
            v2 = verts[face[2]]
        except IndexError:
            continue
        edge1 = v1 - v0
        edge2 = v2 - v0
        h = np.cross(ray_dir, edge2)
        a = np.dot(edge1, h)
        if abs(a) < 1e-8:
            continue
        f = 1.0 / a
        s = ray_origin - v0
        u = f * np.dot(s, h)
        if u < 0.0 or u > 1.0:
            continue
        q = np.cross(s, edge1)
        v = f * np.dot(ray_dir, q)
        if v < 0.0 or u + v > 1.0:
            continue
        t = f * np.dot(edge2, q)
        if 1e-4 < t < best_t and t < max_distance:
            best_t = t
            best_idx = fi
    return best_idx


class Camera:
    """Simple orbit camera around a target point."""

    def __init__(self) -> None:
        self.azimuth = 45.0  # degrees
        self.elevation = 30.0
        self.distance = 10.0
        self.target = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        self.pan_offset = np.array([0.0, 0.0], dtype=np.float32)
        self.orthographic = False

    def orbit(self, daz: float, delv: float) -> None:
        self.azimuth += daz
        self.elevation = max(-89.0, min(89.0, self.elevation + delv))

    def pan(self, dx: float, dy: float) -> None:
        scale = self.distance * 0.002
        self.pan_offset[0] += dx * scale
        self.pan_offset[1] -= dy * scale

    def zoom(self, delta: float) -> None:
        factor = 0.9 if delta > 0 else 1.1
        self.distance = max(0.5, min(200.0, self.distance * factor))

    def eye_position(self) -> np.ndarray:
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        x = self.distance * math.cos(el) * math.sin(az)
        y = self.distance * math.sin(el)
        z = self.distance * math.cos(el) * math.cos(az)
        return self.target + np.array([x, y, z], dtype=np.float32)

    def view_matrix(self) -> np.ndarray:
        eye = self.eye_position()
        forward = self.target - eye
        forward /= np.linalg.norm(forward) + 1e-8
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        right = np.cross(forward, up)
        right /= np.linalg.norm(right) + 1e-8
        up = np.cross(right, forward)
        eye_panned = eye + right * self.pan_offset[0] + up * self.pan_offset[1]
        forward = self.target - eye_panned
        forward /= np.linalg.norm(forward) + 1e-8
        right = np.cross(forward, up)
        right /= np.linalg.norm(right) + 1e-8
        up = np.cross(right, forward)
        mat = np.eye(4, dtype=np.float32)
        mat[0, :3] = right
        mat[1, :3] = up
        mat[2, :3] = -forward
        mat[0, 3] = -np.dot(right, eye_panned)
        mat[1, 3] = -np.dot(up, eye_panned)
        mat[2, 3] = np.dot(forward, eye_panned)
        return mat.T

    def set_standard_view(self, name: str) -> None:
        views = {
            "front": (0.0, 0.0),
            "back": (180.0, 0.0),
            "right": (90.0, 0.0),
            "left": (-90.0, 0.0),
            "top": (0.0, 89.0),
            "bottom": (0.0, -89.0),
        }
        if name in views:
            self.azimuth, self.elevation = views[name]
            self.pan_offset[:] = 0.0

    def frame_points(self, points: List[np.ndarray], padding: float = 1.5) -> None:
        if not points:
            return
        pts = np.array(points, dtype=np.float32)
        center = pts.mean(axis=0)
        extents = pts.max(axis=0) - pts.min(axis=0)
        radius = max(extents.max(), 1.0) * 0.5 * padding
        self.target = center
        self.distance = max(2.0, radius * 2.5)
        self.pan_offset[:] = 0.0

    def projection_matrix(self, aspect: float) -> np.ndarray:
        if self.orthographic:
            half = self.distance * 0.5
            return np.array([
                [1.0 / (half * aspect), 0, 0, 0],
                [0, 1.0 / half, 0, 0],
                [0, 0, -2.0 / 200.0, 0],
                [0, 0, 0, 1],
            ], dtype=np.float32)
        # Perspective
        fov = math.radians(45.0)
        f = 1.0 / math.tan(fov / 2)
        near, far = 0.1, 200.0
        return np.array([
            [f / aspect, 0, 0, 0],
            [0, f, 0, 0],
            [0, 0, (far + near) / (near - far), (2 * far * near) / (near - far)],
            [0, 0, -1, 0],
        ], dtype=np.float32)


class ViewportWidget(QOpenGLWidget if HAS_QT else object):  # type: ignore
    """moderngl-based orbit viewport with full transform support."""

    if HAS_QT:
        selection_changed = pyqtSignal()
        transform_committed = pyqtSignal(object, object, object)

    def __init__(self, parent: Optional[QWidget] = None):
        if HAS_QT:
            super().__init__(parent)
        # else: pure-object stub for headless tests
        self._scene = None
        self.camera = Camera()
        self.shading_mode = "solid"
        self.wireframe = False
        self.show_normals = False
        self.show_edges = False
        self.show_selection_outline = True
        self.gizmo_mode = "translate"
        self._ctx: Optional["moderngl.Context"] = None
        self._prog = None
        self._prog_unlit = None
        self._grid_vbo = None
        self._grid_vao = None
        self._axes_vbo = None
        self._axes_vao = None
        self._last_mouse: Optional[QPoint] = None
        self._dragging = False
        self._gizmo_dragging = False
        self._gizmo_axis: Optional[int] = None
        self._drag_start_mouse: Optional[QPoint] = None
        self._drag_start_transform: Optional[object] = None
        self._click_threshold = 4
        self.toolpath_segments_3d: List[List[np.ndarray]] = []
        # Stock overlay: (ox, oy, width, height, depth, z_top) or None
        self.stock_box: Optional[Tuple[float, float, float, float, float, float]] = None
        if HAS_QT:
            self.setMinimumSize(200, 200)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @property
    def scene(self):
        return self._scene

    def set_scene(self, scene) -> None:
        self._scene = scene
        self.update()

    def toggle_wireframe(self) -> None:
        modes = ["solid", "wireframe", "solid_wire"]
        try:
            idx = modes.index(self.shading_mode)
        except ValueError:
            idx = 0
        self.shading_mode = modes[(idx + 1) % len(modes)]
        self.wireframe = self.shading_mode == "wireframe"
        self.show_edges = self.shading_mode == "solid_wire"
        self.update()

    def set_shading_mode(self, mode: str) -> None:
        if mode not in ("solid", "wireframe", "solid_wire"):
            return
        self.shading_mode = mode
        self.wireframe = mode == "wireframe"
        self.show_edges = mode == "solid_wire"
        self.update()

    def set_standard_view(self, name: str) -> None:
        self.camera.set_standard_view(name)
        self.update()

    def toggle_orthographic(self) -> None:
        self.camera.orthographic = not self.camera.orthographic
        self.update()

    def toggle_normals(self) -> None:
        self.show_normals = not self.show_normals
        self.update()

    def toggle_edges(self) -> None:
        self.show_edges = not self.show_edges
        self.update()

    def frame_all(self) -> None:
        if self._scene is None or not self._scene.objects:
            return
        points = []
        for obj in self._scene.objects:
            if not obj.visible or not obj.mesh.vertices:
                continue
            world = obj.transform.transform_points(np.array(obj.mesh.vertices, dtype=np.float32))
            points.extend(world.tolist())
        if points:
            self.camera.frame_points([np.array(p) for p in points])
            self.update()

    def frame_selected(self) -> None:
        if self._scene is None:
            return
        selected = self._scene.selected_objects()
        if not selected:
            self.frame_all()
            return
        points = []
        for obj in selected:
            if obj.mesh.vertices:
                world = obj.transform.transform_points(np.array(obj.mesh.vertices, dtype=np.float32))
                points.extend(world.tolist())
        if points:
            self.camera.frame_points([np.array(p) for p in points])
            self.update()

    # ------------------------------------------------------------------
    # OpenGL
    # ------------------------------------------------------------------

    def initializeGL(self) -> None:
        if not HAS_MODERNGL:
            return
        try:
            self._ctx = moderngl.create_context()
            self._ctx.enable(moderngl.DEPTH_TEST)
            # Simple unlit shader for grid/axes/gizmos
            self._prog_unlit = self._ctx.program(
                vertex_shader="""
                    #version 330
                    in vec3 in_pos;
                    in vec3 in_color;
                    uniform mat4 mvp;
                    out vec3 v_color;
                    void main() {
                        gl_Position = mvp * vec4(in_pos, 1.0);
                        v_color = in_color;
                    }
                """,
                fragment_shader="""
                    #version 330
                    in vec3 v_color;
                    out vec4 f_color;
                    void main() {
                        f_color = vec4(v_color, 1.0);
                    }
                """,
            )
            # Lit shader for meshes
            self._prog = self._ctx.program(
                vertex_shader="""
                    #version 330
                    in vec3 in_pos;
                    in vec3 in_normal;
                    uniform mat4 mvp;
                    uniform mat4 model;
                    out vec3 v_normal;
                    out vec3 v_pos;
                    void main() {
                        gl_Position = mvp * vec4(in_pos, 1.0);
                        v_normal = mat3(model) * in_normal;
                        v_pos = in_pos;
                    }
                """,
                fragment_shader="""
                    #version 330
                    in vec3 v_normal;
                    in vec3 v_pos;
                    uniform vec3 color;
                    out vec4 f_color;
                    void main() {
                        n = normalize(v_normal);
                        light = normalize(vec3(0.5, 1.0, 0.7));
                        diff = max(dot(n, light), 0.15);
                        f_color = vec4(color * diff, 1.0);
                    }
                """,
            )
            # Grid
            grid = []
            for i in range(-10, 11):
                grid.extend([i, 0, -10, 0.3, 0.3, 0.3, i, 0, 10, 0.3, 0.3, 0.3])
                grid.extend([-10, 0, i, 0.3, 0.3, 0.3, 10, 0, i, 0.3, 0.3, 0.3])
            self._grid_vbo = self._ctx.buffer(np.array(grid, dtype=np.float32).tobytes())
            self._grid_vao = self._ctx.vertex_array(
                self._prog_unlit,
                [(self._grid_vbo, "3f 3f", "in_pos", "in_color")],
            )
            # Axes
            axes = [
                0, 0, 0, 1, 0, 0, 2, 0, 0, 1, 0, 0,
                0, 0, 0, 0, 1, 0, 0, 2, 0, 0, 1, 0,
                0, 0, 0, 0, 0, 1, 0, 0, 2, 0, 0, 1,
            ]
            self._axes_vbo = self._ctx.buffer(np.array(axes, dtype=np.float32).tobytes())
            self._axes_vao = self._ctx.vertex_array(
                self._prog_unlit,
                [(self._axes_vbo, "3f 3f", "in_pos", "in_color")],
            )
        except Exception:
            self._ctx = None

    def resizeGL(self, w: int, h: int) -> None:
        if self._ctx is not None:
            self._ctx.viewport = (0, 0, w, h)

    def paintGL(self) -> None:
        if self._ctx is None:
            return
        self._ctx.clear(0.12, 0.12, 0.14, 1.0)
        aspect = self.width() / max(1, self.height())
        mvp = self.camera.projection_matrix(aspect) @ self.camera.view_matrix()
        # Grid + axes
        if self._grid_vao is not None:
            self._prog_unlit["mvp"].write(mvp.tobytes())
            self._grid_vao.render(moderngl.LINES)
        if self._axes_vao is not None:
            self._axes_vao.render(moderngl.LINES)
        # Meshes
        if self._scene is not None and self._prog is not None:
            for obj in self._scene.objects:
                if not obj.visible or not obj.mesh.vertices or not obj.mesh.faces:
                    continue
                self._draw_mesh(obj, mvp)
                # Selection outline (edge highlight)
                if self.show_selection_outline and self._scene.is_selected(obj):
                    self._draw_selection_outline(obj, mvp)
        # Gizmo for selected objects (drawn after meshes so they overlay)
        if self._scene is not None and self._prog_unlit is not None:
            selected = self._scene.selected_objects()
            if selected:
                self._draw_gizmo(selected[0], mvp)
        # Stock overlay (behind toolpath)
        if self.stock_box is not None and self._prog_unlit is not None:
            self._draw_stock_overlay(mvp)
        # Toolpath overlay (drawn last so it is always visible)
        if self.toolpath_segments_3d and self._prog_unlit is not None:
            self._draw_toolpath_overlay(mvp)

    def set_toolpath_overlay(
        self,
        segments_2d: List[List[Tuple[float, float]]],
        z: float = 0.0,
    ) -> None:
        """Set 2D toolpath segments (XY) to be drawn as a 3D overlay at given Z.

        Each segment is a list of (x, y) points. Rapid moves should be separate segments.
        """
        self.toolpath_segments_3d = [
            [np.array([x, y, z], dtype=np.float32) for x, y in seg]
            for seg in segments_2d
            if len(seg) >= 2
        ]
        self.update()

    def clear_toolpath_overlay(self) -> None:
        """Remove any toolpath overlay."""
        self.toolpath_segments_3d = []
        self.update()

    def set_stock_overlay(
        self,
        origin_x: float,
        origin_y: float,
        width: float,
        height: float,
        depth: float,
        z_top: float = 0.0,
    ) -> None:
        """Set a rectangular stock box overlay (wireframe).

        Box goes from (origin_x, origin_y, z_top - depth) to
        (origin_x + width, origin_y + height, z_top).
        """
        self.stock_box = (
            float(origin_x),
            float(origin_y),
            float(width),
            float(height),
            float(depth),
            float(z_top),
        )
        if HAS_QT:
            self.update()

    def clear_stock_overlay(self) -> None:
        """Remove the stock box overlay."""
        self.stock_box = None
        if HAS_QT:
            self.update()

    def _draw_stock_overlay(self, mvp) -> None:
        """Draw the stock box as a yellow wireframe cube."""
        if self._ctx is None or self._prog_unlit is None or self.stock_box is None:
            return
        ox, oy, w, h, d, z_top = self.stock_box
        z_bot = z_top - d
        # 8 corners
        corners = [
            np.array([ox, oy, z_bot], dtype=np.float32),
            np.array([ox + w, oy, z_bot], dtype=np.float32),
            np.array([ox + w, oy + h, z_bot], dtype=np.float32),
            np.array([ox, oy + h, z_bot], dtype=np.float32),
            np.array([ox, oy, z_top], dtype=np.float32),
            np.array([ox + w, oy, z_top], dtype=np.float32),
            np.array([ox + w, oy + h, z_top], dtype=np.float32),
            np.array([ox, oy + h, z_top], dtype=np.float32),
        ]
        # 12 edges
        edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),  # bottom
            (4, 5), (5, 6), (6, 7), (7, 4),  # top
            (0, 4), (1, 5), (2, 6), (3, 7),  # verticals
        ]
        color = np.array([0.95, 0.75, 0.15], dtype=np.float32)  # amber/yellow
        line_data: List[float] = []
        for a, b in edges:
            line_data.extend(corners[a].tolist())
            line_data.extend(color.tolist())
            line_data.extend(corners[b].tolist())
            line_data.extend(color.tolist())
        if not line_data:
            return
        arr = np.array(line_data, dtype=np.float32)
        vbo = self._ctx.buffer(arr.tobytes())
        vao = self._ctx.vertex_array(
            self._prog_unlit,
            [(vbo, "3f 3f", "in_pos", "in_color")],
        )
        self._prog_unlit["mvp"].write(mvp.tobytes())
        vao.render(moderngl.LINES)
        vbo.release()
        vao.release()

    def _draw_toolpath_overlay(self, mvp) -> None:
        """Draw the current toolpath overlay as bright cyan lines."""
        if self._ctx is None or self._prog_unlit is None or not self.toolpath_segments_3d:
            return
        color = np.array([0.2, 0.9, 0.95], dtype=np.float32)  # cyan
        line_data: List[float] = []
        for seg in self.toolpath_segments_3d:
            for i in range(len(seg) - 1):
                a, b = seg[i], seg[i + 1]
                line_data.extend(a.tolist())
                line_data.extend(color.tolist())
                line_data.extend(b.tolist())
                line_data.extend(color.tolist())
        if not line_data:
            return
        arr = np.array(line_data, dtype=np.float32)
        vbo = self._ctx.buffer(arr.tobytes())
        vao = self._ctx.vertex_array(
            self._prog_unlit,
            [(vbo, "3f 3f", "in_pos", "in_color")],
        )
        self._prog_unlit["mvp"].write(mvp.tobytes())
        vao.render(moderngl.LINES)
        vbo.release()
        vao.release()
