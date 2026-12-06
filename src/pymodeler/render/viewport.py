"""OpenGL viewport widget for PyModeler using moderngl + QOpenGLWidget.

Features:
- Orbit / pan / zoom camera
- Ground grid and RGB axes
- Mesh drawing with flat shading or wireframe
- Selection highlighting
- Toolpath overlay (cyan) and stock box overlay (amber wireframe)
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
    """Return unique undirected edges from a list of faces."""
    edges = set()
    for face in faces:
        n = len(face)
        if n < 2:
            continue
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges.add((min(a, b), max(a, b)))
    return sorted(edges)


class Camera:
    """Simple orbit camera around a target point."""

    def __init__(self) -> None:
        self.azimuth = 45.0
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
        views = {"front": (0.0, 0.0), "back": (180.0, 0.0), "right": (90.0, 0.0),
                 "left": (-90.0, 0.0), "top": (0.0, 89.0), "bottom": (0.0, -89.0)}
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
            return np.array([[1.0 / (half * aspect), 0, 0, 0], [0, 1.0 / half, 0, 0],
                             [0, 0, -2.0 / 200.0, 0], [0, 0, 0, 1]], dtype=np.float32)
        fov = math.radians(45.0)
        f = 1.0 / math.tan(fov / 2)
        near, far = 0.1, 200.0
        return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0],
                         [0, 0, (far + near) / (near - far), (2 * far * near) / (near - far)],
                         [0, 0, -1, 0]], dtype=np.float32)


class ViewportWidget(QOpenGLWidget if HAS_QT else object):  # type: ignore
    """moderngl-based orbit viewport with toolpath + stock overlays."""

    if HAS_QT:
        selection_changed = pyqtSignal()
        transform_committed = pyqtSignal(object, object, object)

    def __init__(self, parent: Optional[QWidget] = None):
        if HAS_QT:
            super().__init__(parent)
        self._scene = None
        self.camera = Camera()
        self.shading_mode = "solid"
        self.wireframe = False
        self.show_normals = False
        self.show_edges = False
        self.show_selection_outline = True
        self.gizmo_mode = "translate"
        self._ctx = None
        self._prog = None
        self._prog_unlit = None
        self.toolpath_segments_3d: List[List[np.ndarray]] = []
        self.stock_boxes: List[Tuple[float, float, float, float, float, float]] = []
        self.stock_box: Optional[Tuple[float, float, float, float, float, float]] = None  # primary / last for compat
        self.show_stock_dimensions = True
        if HAS_QT:
            self.setMinimumSize(200, 200)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @property
    def scene(self):
        return self._scene

    def set_scene(self, scene) -> None:
        self._scene = scene
        self.update()

    def set_toolpath_overlay(self, segments_2d, z: float = 0.0) -> None:
        self.toolpath_segments_3d = [
            [np.array([x, y, z], dtype=np.float32) for x, y in seg]
            for seg in segments_2d if len(seg) >= 2
        ]
        if hasattr(self, "update"):
            self.update()

    def clear_toolpath_overlay(self) -> None:
        self.toolpath_segments_3d = []
        if hasattr(self, "update"):
            self.update()

    def set_stock_overlay(self, width, height, depth, origin_x=0.0, origin_y=0.0,
                          origin_z=0.0, z_top=None) -> None:
        """Set a single rectangular stock box overlay (amber wireframe + optional dims).

        Replaces any existing stock overlays. For multi-body use add_stock_overlay
        or set_stock_overlays.
        """
        top = float(z_top) if z_top is not None else float(origin_z)
        box = (float(origin_x), float(origin_y), top,
               float(width), float(height), float(depth))
        self.stock_boxes = [box]
        self.stock_box = box
        if hasattr(self, "update"):
            self.update()

    def add_stock_overlay(self, width, height, depth, origin_x=0.0, origin_y=0.0,
                          origin_z=0.0, z_top=None) -> None:
        """Add another stock body (multi-body stock visualization)."""
        top = float(z_top) if z_top is not None else float(origin_z)
        box = (float(origin_x), float(origin_y), top,
               float(width), float(height), float(depth))
        self.stock_boxes.append(box)
        self.stock_box = box  # keep primary as the last one
        if hasattr(self, "update"):
            self.update()

    def set_stock_overlays(self, boxes: List[Tuple]) -> None:
        """Replace all stock overlays with a list of (ox, oy, oz, w, h, d) tuples."""
        self.stock_boxes = [tuple(map(float, b)) for b in boxes]
        self.stock_box = self.stock_boxes[-1] if self.stock_boxes else None
        if hasattr(self, "update"):
            self.update()

    def clear_stock_overlay(self) -> None:
        self.stock_boxes = []
        self.stock_box = None
        if hasattr(self, "update"):
            self.update()

    def initializeGL(self) -> None:
        if not HAS_MODERNGL:
            return
        try:
            self._ctx = moderngl.create_context()
            self._ctx.enable(moderngl.DEPTH_TEST)
            self._prog_unlit = self._ctx.program(
                vertex_shader="""#version 330
                    in vec3 in_pos; in vec4 in_color; uniform mat4 mvp; out vec4 v_color;
                    void main() { gl_Position = mvp * vec4(in_pos, 1.0); v_color = in_color; }""",
                fragment_shader="""#version 330
                    in vec4 v_color; out vec4 f_color;
                    void main() { f_color = v_color; }""",
            )
        except Exception:
            self._ctx = None

    def resizeGL(self, w: int, h: int) -> None:
        if self._ctx is not None:
            self._ctx.viewport = (0, 0, w, h)

    def _draw_stock_overlay(self, mvp) -> None:
        if self._ctx is None or self._prog_unlit is None or not self.stock_boxes:
            return
        fill_color = np.array([0.95, 0.70, 0.25, 0.25], dtype=np.float32)
        edge_color = np.array([0.85, 0.50, 0.10, 1.0], dtype=np.float32)
        dim_color = np.array([0.4, 0.7, 0.9, 0.9], dtype=np.float32)
        for ox, oy, oz, w, h, d in self.stock_boxes:
            corners = [
                (ox, oy, oz), (ox + w, oy, oz), (ox + w, oy + h, oz), (ox, oy + h, oz),
                (ox, oy, oz - d), (ox + w, oy, oz - d), (ox + w, oy + h, oz - d), (ox, oy + h, oz - d),
            ]
            # Faces
            faces = [
                (0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
                (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5),
            ]
            tri_data = []
            for f in faces:
                for idx in (f[0], f[1], f[2], f[0], f[2], f[3]):
                    tri_data.extend(corners[idx])
                    tri_data.extend(fill_color.tolist())
            if tri_data:
                arr = np.array(tri_data, dtype=np.float32)
                vbo = self._ctx.buffer(arr.tobytes())
                vao = self._ctx.vertex_array(self._prog_unlit, [(vbo, "3f 4f", "in_pos", "in_color")])
                self._prog_unlit["mvp"].write(mvp.tobytes())
                self._ctx.enable(moderngl.BLEND)
                vao.render(moderngl.TRIANGLES)
                self._ctx.disable(moderngl.BLEND)
                vbo.release()
                vao.release()

            # Edges
            edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
                     (0, 4), (1, 5), (2, 6), (3, 7)]
            line_data = []
            for a, b in edges:
                line_data.extend(corners[a])
                line_data.extend(edge_color.tolist())
                line_data.extend(corners[b])
                line_data.extend(edge_color.tolist())
            if line_data:
                arr = np.array(line_data, dtype=np.float32)
                vbo = self._ctx.buffer(arr.tobytes())
                vao = self._ctx.vertex_array(self._prog_unlit, [(vbo, "3f 4f", "in_pos", "in_color")])
                self._prog_unlit["mvp"].write(mvp.tobytes())
                vao.render(moderngl.LINES)
                vbo.release()
                vao.release()

            # Dimension lines (offset leaders with ticks) if enabled
            if self.show_stock_dimensions and w > 0 and h > 0 and d > 0:
                offset = max(w, h, d) * 0.08 + 2.0
                tick = offset * 0.25
                dim_lines = []
                # X dimension (along front bottom, offset -Y)
                dim_lines.append(((ox, oy - offset, oz), (ox + w, oy - offset, oz)))
                dim_lines.append(((ox, oy - offset - tick, oz), (ox, oy - offset + tick, oz)))
                dim_lines.append(((ox + w, oy - offset - tick, oz), (ox + w, oy - offset + tick, oz)))
                # Y dimension (along left, offset -X)
                dim_lines.append(((ox - offset, oy, oz), (ox - offset, oy + h, oz)))
                dim_lines.append(((ox - offset - tick, oy, oz), (ox - offset + tick, oy, oz)))
                dim_lines.append(((ox - offset - tick, oy + h, oz), (ox - offset + tick, oy + h, oz)))
                # Z dimension (height, offset +X from right front)
                dim_lines.append(((ox + w + offset, oy, oz), (ox + w + offset, oy, oz - d)))
                dim_lines.append(((ox + w + offset - tick, oy, oz), (ox + w + offset + tick, oy, oz)))
                dim_lines.append(((ox + w + offset - tick, oy, oz - d), (ox + w + offset + tick, oy, oz - d)))

                dim_data = []
                for a, b in dim_lines:
                    dim_data.extend(a)
                    dim_data.extend(dim_color.tolist())
                    dim_data.extend(b)
                    dim_data.extend(dim_color.tolist())
                if dim_data:
                    arr = np.array(dim_data, dtype=np.float32)
                    vbo = self._ctx.buffer(arr.tobytes())
                    vao = self._ctx.vertex_array(self._prog_unlit, [(vbo, "3f 4f", "in_pos", "in_color")])
                    self._prog_unlit["mvp"].write(mvp.tobytes())
                    vao.render(moderngl.LINES)
                    vbo.release()
                    vao.release()

    def _draw_toolpath_overlay(self, mvp) -> None:
        if self._ctx is None or self._prog_unlit is None or not self.toolpath_segments_3d:
            return
        color = np.array([0.2, 0.9, 0.95, 1.0], dtype=np.float32)
        line_data = []
        for seg in self.toolpath_segments_3d:
            for i in range(len(seg) - 1):
                line_data.extend(seg[i].tolist())
                line_data.extend(color.tolist())
                line_data.extend(seg[i + 1].tolist())
                line_data.extend(color.tolist())
        if not line_data:
            return
        arr = np.array(line_data, dtype=np.float32)
        vbo = self._ctx.buffer(arr.tobytes())
        vao = self._ctx.vertex_array(self._prog_unlit, [(vbo, "3f 4f", "in_pos", "in_color")])
        self._prog_unlit["mvp"].write(mvp.tobytes())
        vao.render(moderngl.LINES)
        vbo.release()
        vao.release()

    def paintGL(self) -> None:
        if self._ctx is None:
            return
        self._ctx.clear(0.12, 0.12, 0.14, 1.0)
        aspect = self.width() / max(1, self.height())
        mvp = self.camera.projection_matrix(aspect) @ self.camera.view_matrix()
        if self.stock_boxes and self._prog_unlit is not None:
            self._draw_stock_overlay(mvp)
        if self.toolpath_segments_3d and self._prog_unlit is not None:
            self._draw_toolpath_overlay(mvp)

    def mousePressEvent(self, event) -> None:
        if HAS_QT:
            self._last_mouse = event.position().toPoint() if hasattr(event, "position") else event.pos()

    def mouseMoveEvent(self, event) -> None:
            if not HAS_QT or not hasattr(self, "_last_mouse") or self._last_mouse is None:
            return
        pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
        dx = pos.x() - self._last_mouse.x()
        dy = pos.y() - self._last_mouse.y()
        self.camera.orbit(dx * 0.5, -dy * 0.5)
        self._last_mouse = pos
        self.update()

    def wheelEvent(self, event) -> None:
        if HAS_QT:
            self.camera.zoom(event.angleDelta().y())
            self.update()
