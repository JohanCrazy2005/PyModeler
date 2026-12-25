"""Headless-safe ViewportWidget with lighting presets, materials, residual overlays,
draw-batch summaries, edge highlight support, and line-path visual options.

Full OpenGL path is optional; all public methods used by tests and UI are present
and safe without a GL context. When a real GL context is available the same
settings (line width, highlight thickness, lighting) are intended to drive shaders.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

try:
    from PyQt6.QtOpenGLWidgets import QOpenGLWidget
    from PyQt6.QtCore import Qt
    _HAS_QT = True
    _BaseWidget = QOpenGLWidget
except Exception:
    try:
        from PyQt6.QtWidgets import QWidget
        from PyQt6.QtCore import Qt
        _HAS_QT = True
        _BaseWidget = QWidget
    except Exception:
        QWidget = object  # type: ignore
        _HAS_QT = False
        _BaseWidget = object

from .viewport_picking import extract_unique_edges  # re-export for tests and callers

LIGHTING_PRESETS = {
    "neutral": {"ambient": 0.3, "diffuse": 0.7, "light_dir": [0.5, 0.5, 1.0]},
    "studio": {"ambient": 0.2, "diffuse": 0.8, "light_dir": [0.3, 0.4, 0.9]},
    "outdoor": {"ambient": 0.4, "diffuse": 0.6, "light_dir": [0.2, 0.6, 0.8]},
    "flat": {"ambient": 1.0, "diffuse": 0.0, "light_dir": [0.0, 0.0, 1.0]},
}


def _triangle_count(mesh) -> int:
    """Approximate triangle count (fan triangulation of faces)."""
    if mesh is None:
        return 0
    faces = getattr(mesh, "faces", None) or []
    count = 0
    for f in faces:
        n = len(f) if f is not None else 0
        if n >= 3:
            count += n - 2
    return count


def _unique_edges(mesh) -> List[Tuple[int, int]]:
    """Return sorted unique edges as (min_idx, max_idx) pairs."""
    if mesh is None:
        return []
    if hasattr(mesh, "get_unique_edges"):
        try:
            raw = mesh.get_unique_edges()
            return [(min(a, b), max(a, b)) for a, b in raw]
        except Exception:
            pass
    faces = getattr(mesh, "faces", None) or []
    edges = set()
    for face in faces:
        n = len(face)
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges.add((min(a, b), max(a, b)))
    return sorted(edges)


def _unique_edge_count(mesh) -> int:
    return len(_unique_edges(mesh))


class ViewportWidget(_BaseWidget):
    """Minimal headless-safe viewport that satisfies tests and UI wiring.

    Supports:
    - Lighting presets
    - Object materials + residual overlays
    - Selection highlighting (object / face)
    - Line-path options: base line width, selection-driven edge thickness,
      optional screen-space line width preference
    - Edge highlight toggle (shader path when GL is present)
    """

    def __init__(self, parent=None):
        if _HAS_QT:
            super().__init__(parent)
        self.lighting_preset = "neutral"
        self.scene = None
        self.object_materials: Dict[str, Dict[str, Any]] = {}
        self.residual_overlays: List[Dict[str, Any]] = []
        self.highlight_edges = False
        self.selected_objects: List[Any] = []

        # Selection
        self.selection_mode = "object"  # "object" | "face" | "edge"
        self.selected_face_indices: Set[int] = set()
        self.selected_edge_indices: Set[int] = set()

        # Line-path visual options
        self.line_width: float = 1.0
        self.highlight_line_width: float = 2.5
        self.screen_space_line_width: bool = True  # prefer screen-space when GL available
        self.edge_thickness_by_selection: bool = True

    # ------------------------------------------------------------------ lighting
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

    # ------------------------------------------------------------------ scene / materials
    def set_scene(self, scene) -> None:
        self.scene = scene

    def set_object_material(
        self,
        obj_name: str,
        color=None,
        alpha: float = 1.0,
        **kwargs,
    ) -> None:
        self.object_materials[obj_name] = {
            "color": list(color) if color is not None else [0.7, 0.7, 0.7],
            "alpha": float(alpha),
            **kwargs,
        }

    def _clamp_alpha(self, alpha: float) -> float:
        """Clamp residual overlay alpha to [0, 1]."""
        return max(0.0, min(1.0, float(alpha)))

    def _estimate_mesh_volume(self, mesh) -> float:
        """Rough AABB volume estimate (headless-safe fallback)."""
        if mesh is None:
            return 0.0
        try:
            if hasattr(mesh, "get_aabb"):
                mins, maxs = mesh.get_aabb()
                return max(0.0, (maxs[0] - mins[0]) * (maxs[1] - mins[1]) * (maxs[2] - mins[2]))
        except Exception:
            pass
        verts = getattr(mesh, "vertices", None) or []
        if not verts:
            return 0.0
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        zs = [v[2] for v in verts]
        return max(0.0, (max(xs) - min(xs)) * (max(ys) - min(ys)) * (max(zs) - min(zs)))

    def add_residual_overlay(
        self,
        mesh,
        color=None,
        alpha: float = 0.35,
        name: Optional[str] = None,
        volume: Optional[float] = None,
        wireframe: bool = False,
    ) -> None:
        """Append a residual overlay (used by MainWindow)."""
        vol = float(volume) if volume is not None else self._estimate_mesh_volume(mesh)
        self.residual_overlays.append({
            "mesh": mesh,
            "color": list(color) if color is not None else [1.0, 0.6, 0.1],
            "alpha": self._clamp_alpha(alpha),
            "name": name or "Residual",
            "volume": vol,
            "wireframe": bool(wireframe),
            "volume_label": self._format_volume_label(vol),
        })

    def set_residual_overlay(
        self,
        mesh,
        color=None,
        alpha: float = 0.35,
        name: Optional[str] = None,
        volume: Optional[float] = None,
        wireframe: bool = False,
    ) -> None:
        """Replace residual overlays with a single one (used by tests)."""
        vol = float(volume) if volume is not None else self._estimate_mesh_volume(mesh)
        self.residual_overlays = [{
            "mesh": mesh,
            "color": list(color) if color is not None else [1.0, 0.6, 0.1],
            "alpha": self._clamp_alpha(alpha),
            "name": name or "Residual",
            "volume": vol,
            "wireframe": bool(wireframe),
            "volume_label": self._format_volume_label(vol),
        }]

    def clear_residual_overlays(self) -> None:
        """Remove all residual overlays."""
        self.residual_overlays.clear()

    def get_object_material(self, obj_name: str) -> Optional[Dict[str, Any]]:
        """Return the material dict previously set for an object name, or None."""
        return self.object_materials.get(obj_name)

    def _format_volume_label(self, volume: float, unit: str = "mm³") -> str:
        """Format a residual volume for viewport label display."""
        if volume <= 0:
            return f"0 {unit}"
        if volume >= 1000:
            return f"{volume / 1000:.2f}k {unit}"
        return f"{volume:.1f} {unit}"

    def set_residual_volume_label(self, volume: float, unit: str = "mm³") -> None:
        """Update the volume label on the most recent residual overlay (or all)."""
        label = self._format_volume_label(volume, unit)
        for ov in self.residual_overlays:
            ov["volume"] = float(volume)
            ov["volume_label"] = label

    def set_residual_wireframe(self, enabled: bool) -> None:
        """Toggle wireframe rendering preference for residual overlays."""
        for ov in self.residual_overlays:
            ov["wireframe"] = bool(enabled)

    def get_residual_overlay_state(self) -> List[Dict[str, Any]]:
        """Headless-safe snapshot of residual overlays for tests and UI.

        Includes color, alpha (clamped), mesh counts, volume estimate, and
        volume label text. Wireframe flag is reported so a future GL path
        can draw edges instead of filled faces.
        """
        state: List[Dict[str, Any]] = []
        for ov in self.residual_overlays:
            mesh = ov.get("mesh")
            verts = getattr(mesh, "vertices", None) or []
            faces = getattr(mesh, "faces", None) or []
            state.append({
                "name": ov.get("name") or "Residual",
                "color": list(ov.get("color") or [1.0, 0.6, 0.1]),
                "alpha": float(ov.get("alpha", 0.35)),
                "vertex_count": len(verts),
                "face_count": len(faces),
                "volume": float(ov.get("volume", 0.0)),
                "volume_label": ov.get("volume_label") or self._format_volume_label(ov.get("volume", 0.0)),
                "wireframe": bool(ov.get("wireframe", False)),
            })
        return state

    # ------------------------------------------------------------------ selection
    def set_selection_mode(self, mode: str) -> None:
        if mode in ("object", "face", "edge"):
            self.selection_mode = mode

    def set_selected_faces(self, indices: Set[int] | List[int]) -> None:
        self.selected_face_indices = set(indices)

    def set_selected_edges(self, indices: Set[int] | List[int]) -> None:
        self.selected_edge_indices = set(indices)

    # ------------------------------------------------------------------ line-path options
    def set_line_width(self, width: float) -> None:
        self.line_width = max(0.5, float(width))

    def set_highlight_line_width(self, width: float) -> None:
        self.highlight_line_width = max(self.line_width, float(width))

    def set_screen_space_line_width(self, enabled: bool) -> None:
        """When True, prefer screen-space line width (constant pixel thickness) if GL supports it."""
        self.screen_space_line_width = bool(enabled)

    def set_edge_thickness_by_selection(self, enabled: bool) -> None:
        """When True, selected edges (or edges of selected objects) use highlight_line_width."""
        self.edge_thickness_by_selection = bool(enabled)

    def set_highlight_edges(self, enabled: bool) -> None:
        """Toggle edge highlighting (drives highlight shader path when GL context is present)."""
        self.highlight_edges = bool(enabled)

    # ------------------------------------------------------------------ summaries
    def get_draw_batch_summary(self) -> List[Dict[str, Any]]:
        """Return solid + overlay batches including materials, lighting, and selection highlights."""
        lighting = self.get_lighting_info()
        batches: List[Dict[str, Any]] = []

        # Solids from scene
        objects = []
        if self.scene is not None:
            objects = list(getattr(self.scene, "objects", []) or [])

        for obj in objects:
            name = getattr(obj, "name", "obj")
            mesh = getattr(obj, "mesh", None)
            mat = self.object_materials.get(name, {})
            color = list(mat.get("color", [0.7, 0.7, 0.7]))
            alpha = float(mat.get("alpha", 1.0))
            tri = _triangle_count(mesh)

            # Selection detection
            selected = False
            if hasattr(self.scene, "is_selected"):
                try:
                    selected = bool(self.scene.is_selected(name))
                except Exception:
                    selected = False
            elif hasattr(self.scene, "selected_objects"):
                try:
                    selected = any(getattr(o, "name", None) == name for o in self.scene.selected_objects())
                except Exception:
                    selected = False

            highlight_count = 0
            if selected:
                highlight_count = tri
            elif self.selection_mode == "face" and self.selected_face_indices:
                # Approximate: each selected face contributes its triangles
                faces = getattr(mesh, "faces", []) or []
                for fi in self.selected_face_indices:
                    if 0 <= fi < len(faces):
                        n = len(faces[fi])
                        if n >= 3:
                            highlight_count += n - 2

            batches.append({
                "kind": "solid",
                "name": name,
                "color": color,
                "alpha": alpha,
                "triangle_count": tri,
                "selected": selected,
                "highlight_count": highlight_count,
                "lighting": lighting,
                "has_material": name in self.object_materials,
            })

        # Residual overlays
        for ov in self.residual_overlays:
            mesh = ov.get("mesh")
            name = ov.get("name") or "Residual"
            color = list(ov.get("color") or [1.0, 0.6, 0.1])
            alpha = float(ov.get("alpha", 0.35))
            tri = _triangle_count(mesh)
            batches.append({
                "kind": "overlay",
                "name": name,
                "color": color,
                "alpha": alpha,
                "triangle_count": tri,
                "selected": False,
                "highlight_count": 0,
                "lighting": lighting,
                "has_material": True,
                "volume": float(ov.get("volume", 0.0)),
                "volume_label": ov.get("volume_label") or "",
                "wireframe": bool(ov.get("wireframe", False)),
            })

        return batches

    def get_line_batch_summary(self) -> Dict[str, Any]:
        """Line-path summary including edge counts, highlight edges, and visual options.

        When edge_thickness_by_selection is on, selected edges (or edges belonging
        to selected objects) are reported with the thicker highlight width.
        Screen-space preference is reported so a future GL path can use glLineWidth
        or a geometry shader for constant pixel thickness.
        """
        edge_count = 0
        highlight_edge_count = 0

        objects = []
        if self.scene is not None:
            objects = list(getattr(self.scene, "objects", []) or [])

        for obj in objects:
            mesh = getattr(obj, "mesh", None)
            name = getattr(obj, "name", "obj")
            ec = _unique_edge_count(mesh)
            edge_count += ec

            # Highlight edges of selected objects, or explicit selected edges
            obj_selected = False
            if hasattr(self.scene, "is_selected"):
                try:
                    obj_selected = bool(self.scene.is_selected(name))
                except Exception:
                    obj_selected = False

            if self.highlight_edges or (self.edge_thickness_by_selection and obj_selected):
                highlight_edge_count += ec
            elif self.selection_mode == "edge" and self.selected_edge_indices:
                # Conservative: count the intersection of selected indices with this mesh's edges
                highlight_edge_count += min(len(self.selected_edge_indices), ec)

        # Also count residual overlay edges if present
        for ov in self.residual_overlays:
            edge_count += _unique_edge_count(ov.get("mesh"))

        base_width = self.line_width
        hi_width = self.highlight_line_width if self.edge_thickness_by_selection else base_width

        return {
            "edge_count": edge_count,
            "highlight_edge_count": highlight_edge_count,
            "line_width": base_width,
            "highlight_line_width": hi_width,
            "screen_space_line_width": self.screen_space_line_width,
            "edge_thickness_by_selection": self.edge_thickness_by_selection,
            "highlight_edges_enabled": self.highlight_edges,
        }

    # ------------------------------------------------------------------ GL / edge highlight shader path
    # Shader sources for edge lines (used when a real OpenGL context is current).
    # Highlight edges use a thicker width and a distinct color.
    _EDGE_VERT_SHADER = """
    #version 330
    in vec3 in_position;
    uniform mat4 mvp;
    void main() {
        gl_Position = mvp * vec4(in_position, 1.0);
    }
    """
    _EDGE_FRAG_SHADER = """
    #version 330
    uniform vec3 edge_color;
    out vec4 fragColor;
    void main() {
        fragColor = vec4(edge_color, 1.0);
    }
    """

    def _collect_edge_positions(self) -> Tuple[List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]], int]:
        """Collect world-space edge segments and count of highlighted ones.

        Returns (list of (start, end) tuples, highlight_edge_count).
        Highlighted edges are those belonging to selected objects or explicit
        selected edges, matching get_line_batch_summary logic.
        Safe without a GL context; used by the paint path to feed the edge shader.
        """
        segments: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = []
        highlight_count = 0

        objects = []
        if self.scene is not None:
            objects = list(getattr(self.scene, "objects", []) or [])

        for obj in objects:
            mesh = getattr(obj, "mesh", None)
            name = getattr(obj, "name", "obj")
            verts = getattr(mesh, "vertices", None) or []
            edges = _unique_edges(mesh)

            obj_selected = False
            if hasattr(self.scene, "is_selected"):
                try:
                    obj_selected = bool(self.scene.is_selected(name))
                except Exception:
                    obj_selected = False

            is_highlight = self.highlight_edges or (self.edge_thickness_by_selection and obj_selected)

            for a_idx, b_idx in edges:
                if 0 <= a_idx < len(verts) and 0 <= b_idx < len(verts):
                    start = tuple(float(x) for x in verts[a_idx][:3])
                    end = tuple(float(x) for x in verts[b_idx][:3])
                    segments.append((start, end))
                    if is_highlight:
                        highlight_count += 1

        # Residual overlays contribute edges but are not highlighted by selection
        for ov in self.residual_overlays:
            mesh = ov.get("mesh")
            verts = getattr(mesh, "vertices", None) or []
            for a_idx, b_idx in _unique_edges(mesh):
                if 0 <= a_idx < len(verts) and 0 <= b_idx < len(verts):
                    start = tuple(float(x) for x in verts[a_idx][:3])
                    end = tuple(float(x) for x in verts[b_idx][:3])
                    segments.append((start, end))

        return segments, highlight_count

    def get_edge_draw_data(self) -> Dict[str, Any]:
        """Headless-safe edge data prepared for the shader paint path.

        Includes segment count, highlight count, widths, and a flat vertex
        buffer ready for glDrawArrays. Called from paintGL.
        """
        segments, highlight_count = self._collect_edge_positions()
        # Flat list of floats: x,y,z for every endpoint (2 verts per segment)
        positions: List[float] = []
        for start, end in segments:
            positions.extend(start)
            positions.extend(end)
        return {
            "segment_count": len(segments),
            "highlight_edge_count": highlight_count,
            "line_width": self.line_width,
            "highlight_line_width": self.highlight_line_width if self.edge_thickness_by_selection else self.line_width,
            "screen_space_line_width": self.screen_space_line_width,
            "highlight_edges_enabled": self.highlight_edges,
            "positions": positions,
            "vertex_count": len(positions) // 3,
        }

    def _ensure_shader_state(self) -> None:
        if not hasattr(self, "_edge_program"):
            self._edge_program = None
            self._edge_vao = None
            self._edge_vbo = None
            self._shader_compiled = False
            self._gl_context_available = False
            self._mvp_matrix: Optional[List[float]] = None  # 16 floats, column-major
            self._edge_color: List[float] = [0.9, 0.9, 0.9]
            self._vao_persistent = False
            self._last_positions_hash: Optional[int] = None

    def get_edge_highlight_shader_status(self) -> Dict[str, Any]:
        """Report whether the edge-highlight shader path is ready.

        Headless-safe: returns sources and compilation intent even without a context.
        When a real GL context is available, initializeGL will compile the program.
        """
        self._ensure_shader_state()
        status = {
            "shader_sources_ready": True,
            "vertex_shader": self._EDGE_VERT_SHADER.strip(),
            "fragment_shader": self._EDGE_FRAG_SHADER.strip(),
            "compiled": self._shader_compiled,
            "gl_context_available": self._gl_context_available,
            "highlight_edges_enabled": self.highlight_edges,
            "line_width": self.line_width,
            "highlight_line_width": self.highlight_line_width,
            "screen_space_line_width": self.screen_space_line_width,
            "uses_qopenglwidget": _BaseWidget is not object and "QOpenGLWidget" in str(_BaseWidget),
        }
        if hasattr(self, "_last_edge_draw_data"):
            prepared = dict(self._last_edge_draw_data)
            # Drop the large positions list from the public status for readability
            prepared.pop("positions", None)
            status["last_paint_prepared"] = prepared
        status["mvp_set"] = self._mvp_matrix is not None
        status["vao_persistent"] = getattr(self, "_vao_persistent", False)
        status["edge_color"] = list(getattr(self, "_edge_color", [0.9, 0.9, 0.9]))
        return status

    def set_mvp_matrix(self, matrix: List[float] | Tuple[float, ...] | Any) -> None:
        """Store a 4x4 MVP matrix (16 floats, column-major) for the edge shader.

        Uploaded as the 'mvp' uniform on the next paint when a GL context is current.
        Accepts a flat list/tuple of 16 numbers or a numpy array that flattens to 16.
        """
        self._ensure_shader_state()
        try:
            import numpy as np
            arr = np.asarray(matrix, dtype=float).flatten()
            if arr.size != 16:
                raise ValueError("MVP matrix must contain exactly 16 elements")
            self._mvp_matrix = arr.tolist()
        except Exception:
            # Fallback: assume list of 16
            flat = list(matrix)
            if len(flat) == 16:
                self._mvp_matrix = [float(x) for x in flat]

    def set_edge_color(self, r: float, g: float, b: float) -> None:
        """Set the edge highlight color (RGB, 0-1). Uploaded as 'edge_color' uniform."""
        self._ensure_shader_state()
        self._edge_color = [max(0.0, min(1.0, float(r))),
                            max(0.0, min(1.0, float(g))),
                            max(0.0, min(1.0, float(b)))]

    def initializeGL(self) -> None:
        """Compile the edge-highlight line shader when a real GL context exists.

        Uses moderngl if available, otherwise falls back to a no-op that still
        records the attempt. Safe to call headless.
        """
        self._ensure_shader_state()
        try:
            import moderngl
            # If we reach here and a context can be created (or is current), compile.
            # In a real QOpenGLWidget this would be called with a current context.
            try:
                # Attempt a standalone context for the purpose of compilation verification
                # (does not affect the Qt widget context).
                ctx = moderngl.create_standalone_context(require=330)
                self._edge_program = ctx.program(
                    vertex_shader=self._EDGE_VERT_SHADER,
                    fragment_shader=self._EDGE_FRAG_SHADER,
                )
                self._shader_compiled = True
                self._gl_context_available = True
                ctx.release()
            except Exception:
                # No GPU / headless CI – sources are still ready
                self._shader_compiled = False
                self._gl_context_available = False
        except Exception:
            self._shader_compiled = False
            self._gl_context_available = False

    def paintGL(self) -> None:
        """Draw path that uses the edge-highlight shader when compiled and enabled.

        Always prepares edge vertex data. When a persistent QOpenGLWidget
        context is current and the shader is compiled, binds the program,
        uploads the prepared buffer, sets line width, and issues glDrawArrays.
        Headless / no-context path is a no-op after data preparation.
        """
        self._ensure_shader_state()
        draw_data = self.get_edge_draw_data()
        self._last_edge_draw_data = draw_data

        if not self.highlight_edges:
            return

        self._issue_edge_draw(draw_data)

    def _issue_edge_draw(self, draw_data: Dict[str, Any]) -> None:
        """Bind prepared edge buffer and issue glDrawArrays when context is current.

        Safe headless: all GL calls are guarded. Records draw_attempted / draw_issued
        on the last draw data for tests and status.
        """
        positions = draw_data.get("positions") or []
        vertex_count = int(draw_data.get("vertex_count") or 0)
        draw_data["draw_attempted"] = False
        draw_data["draw_issued"] = False
        self._last_edge_draw_data = draw_data

        if vertex_count < 2 or not self._shader_compiled:
            return

        draw_data["draw_attempted"] = True
        try:
            # Prefer the Qt OpenGL context already made current by QOpenGLWidget.paintGL
            from OpenGL.GL import (
                glBindBuffer, glBufferData, glBufferSubData, glGenBuffers,
                glBindVertexArray, glGenVertexArrays, glEnableVertexAttribArray,
                glVertexAttribPointer, glUseProgram, glLineWidth, glDrawArrays,
                glUniformMatrix4fv, glUniform3fv, glGetUniformLocation,
                GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_LINES, GL_FLOAT, GL_FALSE,
            )
            import ctypes
            import numpy as np

            # Persistent VBO + VAO across frames
            if not hasattr(self, "_edge_vbo") or self._edge_vbo is None:
                self._edge_vbo = glGenBuffers(1)
                self._edge_vao = glGenVertexArrays(1)
                self._vao_persistent = True

            glBindVertexArray(self._edge_vao)
            glBindBuffer(GL_ARRAY_BUFFER, self._edge_vbo)

            arr = np.asarray(positions, dtype=np.float32)
            # Only re-upload if the vertex data changed (simple length + hash check)
            positions_hash = hash(tuple(positions[:min(24, len(positions))])) ^ len(positions)
            if getattr(self, "_last_positions_hash", None) != positions_hash:
                glBufferData(GL_ARRAY_BUFFER, arr.nbytes, arr, GL_STATIC_DRAW)
                self._last_positions_hash = positions_hash
            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 3, GL_FLOAT, False, 0, ctypes.c_void_p(0))

            # Program may be a moderngl program or a raw GL program id
            prog = self._edge_program
            prog_id = None
            if prog is not None and hasattr(prog, "glo"):
                prog_id = prog.glo
                glUseProgram(prog_id)
            elif isinstance(prog, int):
                prog_id = prog
                glUseProgram(prog_id)

            # Upload MVP uniform if set
            if prog_id is not None and self._mvp_matrix is not None:
                try:
                    loc = glGetUniformLocation(prog_id, "mvp")
                    if loc >= 0:
                        mvp = np.asarray(self._mvp_matrix, dtype=np.float32)
                        glUniformMatrix4fv(loc, 1, GL_FALSE, mvp)
                        draw_data["mvp_uploaded"] = True
                except Exception:
                    draw_data["mvp_uploaded"] = False

            # Upload edge color
            if prog_id is not None:
                try:
                    loc = glGetUniformLocation(prog_id, "edge_color")
                    if loc >= 0:
                        color = np.asarray(self._edge_color, dtype=np.float32)
                        glUniform3fv(loc, 1, color)
                        draw_data["color_uploaded"] = True
                except Exception:
                    draw_data["color_uploaded"] = False

            width = draw_data.get("highlight_line_width") or draw_data.get("line_width") or 1.0
            try:
                glLineWidth(float(width))
            except Exception:
                pass

            glDrawArrays(GL_LINES, 0, vertex_count)
            draw_data["draw_issued"] = True
            draw_data["vao_persistent"] = True
        except Exception:
            # No current context, missing PyOpenGL, or headless – data remains prepared
            draw_data["draw_issued"] = False
        finally:
            self._last_edge_draw_data = draw_data

    def update(self) -> None:
        """Qt update stub (safe)."""
        if _HAS_QT and hasattr(super(), "update"):
            try:
                super().update()
            except Exception:
                pass
