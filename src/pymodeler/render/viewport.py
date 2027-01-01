"""Headless-safe ViewportWidget with multipass edge colors and residual overlays."""
from __future__ import annotations
from typing import Any, Dict, List, Optional, Set, Tuple
import math
import numpy as np
import os as _os

def _prefer_qwidget() -> bool:
    if _os.environ.get("PYMODELER_HEADLESS", "").lower() in ("1", "true", "yes"):
        return True
    platform = (_os.environ.get("QT_QPA_PLATFORM") or "").lower()
    if platform in ("offscreen", "minimal", "null"):
        return True
    if not _os.environ.get("DISPLAY") and not _os.environ.get("WAYLAND_DISPLAY"):
        if _os.name == "posix":
            return True
    return False

try:
    from PyQt6.QtCore import Qt
    if _prefer_qwidget():
        from PyQt6.QtWidgets import QWidget
        _HAS_QT = True
        _BaseWidget = QWidget
    else:
        try:
            from PyQt6.QtOpenGLWidgets import QOpenGLWidget
            _HAS_QT = True
            _BaseWidget = QOpenGLWidget
        except Exception:
            from PyQt6.QtWidgets import QWidget
            _HAS_QT = True
            _BaseWidget = QWidget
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

try:
    from .viewport_picking import extract_unique_edges  # re-export
except Exception:
    def extract_unique_edges(mesh):
        return _unique_edges(mesh)

LIGHTING_PRESETS = {
    "neutral": {"ambient": 0.3, "diffuse": 0.7, "light_dir": [0.5, 0.5, 1.0]},
    "studio": {"ambient": 0.2, "diffuse": 0.8, "light_dir": [0.3, 0.4, 0.9]},
    "outdoor": {"ambient": 0.4, "diffuse": 0.6, "light_dir": [0.2, 0.6, 0.8]},
    "flat": {"ambient": 1.0, "diffuse": 0.0, "light_dir": [0.0, 0.0, 1.0]},
}

def _triangle_count(mesh) -> int:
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
    if mesh is None:
        return []
    if hasattr(mesh, "get_unique_edges"):
        try:
            return [(min(a, b), max(a, b)) for a, b in mesh.get_unique_edges()]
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
    def __init__(self, parent=None):
        if _HAS_QT:
            try:
                super().__init__(parent)
            except Exception:
                pass
        self.lighting_preset = "neutral"
        self.scene = None
        self.object_materials: Dict[str, Dict[str, Any]] = {}
        self.residual_overlays: List[Dict[str, Any]] = []
        self.highlight_edges = False
        self.selected_objects: List[Any] = []
        self.selection_mode = "object"
        self.selected_face_indices: Set[int] = set()
        self.selected_edge_indices: Set[int] = set()
        self.line_width: float = 1.0
        self.highlight_line_width: float = 2.5
        self.screen_space_line_width: bool = True
        self.edge_thickness_by_selection: bool = True
        self.camera = Camera()
        self.toolpath_segments_3d: List[Any] = []
        self.stock_box = None

    def set_lighting_preset(self, name: str) -> None:
        if name in LIGHTING_PRESETS:
            self.lighting_preset = name

    def get_lighting_info(self) -> Dict[str, Any]:
        p = LIGHTING_PRESETS.get(self.lighting_preset, LIGHTING_PRESETS["neutral"])
        return {"preset": self.lighting_preset, "ambient": p["ambient"], "diffuse": p["diffuse"], "light_dir": list(p["light_dir"])}

    def set_scene(self, scene) -> None:
        self.scene = scene

    def set_object_material(self, obj_name: str, color=None, alpha: float = 1.0, material=None, name=None, **kwargs) -> None:
        entry = {"color": list(color) if color is not None else [0.7, 0.7, 0.7], "alpha": self._clamp_alpha(alpha), **kwargs}
        if material is not None:
            if isinstance(material, dict):
                vm = ViewportMaterial.from_material_dict(material)
                entry["color"] = list(vm.color)
                entry["name"] = vm.name
            elif isinstance(material, ViewportMaterial):
                entry["color"] = list(material.color)
                entry["name"] = material.name
        if name is not None:
            entry["name"] = name
        if "name" not in entry:
            entry["name"] = obj_name
        self.object_materials[obj_name] = entry

    def get_all_object_materials(self) -> Dict[str, Dict[str, Any]]:
        return dict(self.object_materials)

    def clear_object_materials(self) -> None:
        self.object_materials.clear()

    def set_toolpath_overlay(self, segments, z: float = 0.0) -> None:
        self.toolpath_segments_3d = []
        for seg in segments or []:
            pts = []
            for p in seg:
                if len(p) >= 3:
                    pts.append((float(p[0]), float(p[1]), float(p[2])))
                else:
                    pts.append((float(p[0]), float(p[1]), float(z)))
            self.toolpath_segments_3d.append(pts)

    def clear_toolpath_overlay(self) -> None:
        self.toolpath_segments_3d = []

    def set_stock_overlay(self, width: float, height: float, depth: float = 5.0, origin_x: float = 0.0, origin_y: float = 0.0, origin_z: float = 0.0) -> None:
        self.stock_box = (float(origin_x), float(origin_y), float(origin_z), float(width), float(height), float(depth))

    def clear_stock_overlay(self) -> None:
        self.stock_box = None

    def project_world_to_screen(self, world_point) -> Optional[tuple]:
        # Headless stub: return a plausible screen coordinate
        try:
            wp = np.asarray(world_point, dtype=float)
            eye = self.camera.get_eye()
            # Simple perspective-ish projection
            d = np.linalg.norm(wp - eye) + 1e-6
            return (float(wp[0] / d * 400 + 400), float(wp[1] / d * 300 + 300))
        except Exception:
            return (0.0, 0.0)

    def _clamp_alpha(self, alpha: float) -> float:
        return max(0.0, min(1.0, float(alpha)))

    def _estimate_mesh_volume(self, mesh) -> float:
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
        xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
        return max(0.0, (max(xs) - min(xs)) * (max(ys) - min(ys)) * (max(zs) - min(zs)))

    def _format_volume_label(self, volume: float, unit: str = "mm³") -> str:
        if volume <= 0:
            return f"0 {unit}"
        if volume >= 1000:
            return f"{volume / 1000:.2f}k {unit}"
        return f"{volume:.1f} {unit}"

    def add_residual_overlay(self, mesh, color=None, alpha: float = 0.35, name: Optional[str] = None, volume: Optional[float] = None, wireframe: bool = False) -> None:
        vol = float(volume) if volume is not None else self._estimate_mesh_volume(mesh)
        self.residual_overlays.append({"mesh": mesh, "color": list(color) if color is not None else [1.0, 0.6, 0.1], "alpha": self._clamp_alpha(alpha), "name": name or "Residual", "volume": vol, "wireframe": bool(wireframe), "volume_label": self._format_volume_label(vol)})

    def set_residual_overlay(self, mesh, color=None, alpha: float = 0.35, name: Optional[str] = None, volume: Optional[float] = None, wireframe: bool = False) -> None:
        vol = float(volume) if volume is not None else self._estimate_mesh_volume(mesh)
        self.residual_overlays = [{"mesh": mesh, "color": list(color) if color is not None else [1.0, 0.6, 0.1], "alpha": self._clamp_alpha(alpha), "name": name or "Residual", "volume": vol, "wireframe": bool(wireframe), "volume_label": self._format_volume_label(vol)}]

    def clear_residual_overlays(self) -> None:
        self.residual_overlays.clear()

    def get_object_material(self, obj_name: str) -> Optional[Dict[str, Any]]:
        return self.object_materials.get(obj_name)

    def set_residual_volume_label(self, volume: float, unit: str = "mm³") -> None:
        label = self._format_volume_label(volume, unit)
        for ov in self.residual_overlays:
            ov["volume"] = float(volume)
            ov["volume_label"] = label

    def set_residual_wireframe(self, enabled: bool) -> None:
        for ov in self.residual_overlays:
            ov["wireframe"] = bool(enabled)

    def get_residual_overlay_state(self) -> List[Dict[str, Any]]:
        state = []
        for ov in self.residual_overlays:
            mesh = ov.get("mesh")
            verts = getattr(mesh, "vertices", None) or []
            faces = getattr(mesh, "faces", None) or []
            state.append({"name": ov.get("name") or "Residual", "color": list(ov.get("color") or [1.0, 0.6, 0.1]), "alpha": float(ov.get("alpha", 0.35)), "vertex_count": len(verts), "face_count": len(faces), "volume": float(ov.get("volume", 0.0)), "volume_label": ov.get("volume_label") or self._format_volume_label(ov.get("volume", 0.0)), "wireframe": bool(ov.get("wireframe", False))})
        return state

    def set_selection_mode(self, mode: str) -> None:
        if mode in ("object", "face", "edge"):
            self.selection_mode = mode

    def set_selected_faces(self, indices) -> None:
        self.selected_face_indices = set(indices)

    def set_selected_edges(self, indices) -> None:
        self.selected_edge_indices = set(indices)

    def set_line_width(self, width: float) -> None:
        self.line_width = max(0.5, float(width))

    def set_highlight_line_width(self, width: float) -> None:
        self.highlight_line_width = max(self.line_width, float(width))

    def set_screen_space_line_width(self, enabled: bool) -> None:
        self.screen_space_line_width = bool(enabled)

    def set_edge_thickness_by_selection(self, enabled: bool) -> None:
        self.edge_thickness_by_selection = bool(enabled)

    def set_highlight_edges(self, enabled: bool) -> None:
        self.highlight_edges = bool(enabled)

    def get_draw_batch_summary(self) -> List[Dict[str, Any]]:
        lighting = self.get_lighting_info()
        batches = []
        objects = list(getattr(self.scene, "objects", []) or []) if self.scene is not None else []
        for obj in objects:
            name = getattr(obj, "name", "obj")
            mesh = getattr(obj, "mesh", None)
            mat = self.object_materials.get(name, {})
            color = list(mat.get("color", [0.7, 0.7, 0.7]))
            alpha = float(mat.get("alpha", 1.0))
            tri = _triangle_count(mesh)
            selected = False
            if hasattr(self.scene, "is_selected"):
                try:
                    selected = bool(self.scene.is_selected(name))
                except Exception:
                    selected = False
            highlight_count = tri if selected else 0
            batches.append({"kind": "solid", "name": name, "color": color, "alpha": alpha, "triangle_count": tri, "selected": selected, "highlight_count": highlight_count, "lighting": lighting, "has_material": name in self.object_materials})
        for ov in self.residual_overlays:
            mesh = ov.get("mesh")
            batches.append({"kind": "overlay", "name": ov.get("name") or "Residual", "color": list(ov.get("color") or [1.0, 0.6, 0.1]), "alpha": float(ov.get("alpha", 0.35)), "triangle_count": _triangle_count(mesh), "selected": False, "highlight_count": 0, "lighting": lighting, "has_material": True, "volume": float(ov.get("volume", 0.0)), "volume_label": ov.get("volume_label") or "", "wireframe": bool(ov.get("wireframe", False))})
        return batches

    def get_line_batch_summary(self) -> Dict[str, Any]:
        edge_count = 0
        highlight_edge_count = 0
        objects = list(getattr(self.scene, "objects", []) or []) if self.scene is not None else []
        for obj in objects:
            mesh = getattr(obj, "mesh", None)
            name = getattr(obj, "name", "obj")
            ec = _unique_edge_count(mesh)
            edge_count += ec
            obj_selected = False
            if hasattr(self.scene, "is_selected"):
                try:
                    obj_selected = bool(self.scene.is_selected(name))
                except Exception:
                    pass
            if self.highlight_edges or (self.edge_thickness_by_selection and obj_selected):
                highlight_edge_count += ec
        for ov in self.residual_overlays:
            edge_count += _unique_edge_count(ov.get("mesh"))
        hi_width = self.highlight_line_width if self.edge_thickness_by_selection else self.line_width
        return {"edge_count": edge_count, "highlight_edge_count": highlight_edge_count, "line_width": self.line_width, "highlight_line_width": hi_width, "screen_space_line_width": self.screen_space_line_width, "edge_thickness_by_selection": self.edge_thickness_by_selection, "highlight_edges_enabled": self.highlight_edges}

    _EDGE_VERT_SHADER = """#version 330
in vec3 in_position; uniform mat4 mvp; void main() { gl_Position = mvp * vec4(in_position, 1.0); }"""
    _EDGE_FRAG_SHADER = """#version 330
uniform vec3 edge_color; out vec4 fragColor; void main() { fragColor = vec4(edge_color, 1.0); }"""

    # Geometry shader for constant screen-space width lines (expands GL_LINES to quads).
    # Used when screen_space_line_width is True and the program compiles.
    _EDGE_GEO_SHADER = """#version 330
layout(lines) in;
layout(triangle_strip, max_vertices = 4) out;
uniform float u_line_width;
uniform vec2 u_viewport;
void main() {
    vec4 p0 = gl_in[0].gl_Position;
    vec4 p1 = gl_in[1].gl_Position;
    // Clip to NDC
    vec2 n0 = p0.xy / p0.w;
    vec2 n1 = p1.xy / p1.w;
    vec2 dir = normalize(n1 - n0);
    vec2 perp = vec2(-dir.y, dir.x);
    // Half-width in NDC
    float hw = (u_line_width / u_viewport.y) * 0.5;
    vec2 offset = perp * hw;
    // Emit quad (triangle strip)
    gl_Position = vec4(n0 + offset, 0.0, 1.0); EmitVertex();
    gl_Position = vec4(n0 - offset, 0.0, 1.0); EmitVertex();
    gl_Position = vec4(n1 + offset, 0.0, 1.0); EmitVertex();
    gl_Position = vec4(n1 - offset, 0.0, 1.0); EmitVertex();
    EndPrimitive();
}"""

    def _collect_edge_positions(self):
        base_segments = []
        selection_segments = []
        objects = list(getattr(self.scene, "objects", []) or []) if self.scene is not None else []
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
                    pass
            use_sel = self.edge_thickness_by_selection and obj_selected
            for ei, (a_idx, b_idx) in enumerate(edges):
                if 0 <= a_idx < len(verts) and 0 <= b_idx < len(verts):
                    start = tuple(float(x) for x in verts[a_idx][:3])
                    end = tuple(float(x) for x in verts[b_idx][:3])
                    edge_selected = use_sel
                    if (not edge_selected and self.selection_mode == "edge" and self.selected_edge_indices and ei in self.selected_edge_indices):
                        edge_selected = True
                    (selection_segments if edge_selected else base_segments).append((start, end))
        for ov in self.residual_overlays:
            mesh = ov.get("mesh")
            verts = getattr(mesh, "vertices", None) or []
            for a_idx, b_idx in _unique_edges(mesh):
                if 0 <= a_idx < len(verts) and 0 <= b_idx < len(verts):
                    start = tuple(float(x) for x in verts[a_idx][:3])
                    end = tuple(float(x) for x in verts[b_idx][:3])
                    base_segments.append((start, end))
        return base_segments, selection_segments

    def get_edge_draw_data(self) -> Dict[str, Any]:
        base_segments, selection_segments = self._collect_edge_positions()
        def _flatten(segments):
            positions = []
            for start, end in segments:
                positions.extend(start); positions.extend(end)
            return positions
        base_positions = _flatten(base_segments)
        selection_positions = _flatten(selection_segments)
        positions = base_positions + selection_positions
        hi_width = self.highlight_line_width if self.edge_thickness_by_selection else self.line_width
        self._ensure_shader_state()
        return {
            "segment_count": len(base_segments) + len(selection_segments),
            "base_segment_count": len(base_segments),
            "highlight_edge_count": len(selection_segments),
            "selection_segment_count": len(selection_segments),
            "line_width": self.line_width,
            "highlight_line_width": hi_width,
            "screen_space_line_width": self.screen_space_line_width,
            "highlight_edges_enabled": self.highlight_edges,
            "multi_pass": True,
            "base_edge_color": list(getattr(self, "_base_edge_color", [0.35, 0.35, 0.35])),
            "selection_edge_color": list(getattr(self, "_edge_color", [0.2, 0.7, 1.0])),
            "positions": positions,
            "base_positions": base_positions,
            "selection_positions": selection_positions,
            "vertex_count": len(positions) // 3,
            "base_vertex_count": len(base_positions) // 3,
            "selection_vertex_count": len(selection_positions) // 3,
        }

    def _ensure_shader_state(self) -> None:
        if not hasattr(self, "_edge_program"):
            self._edge_program = None
            self._edge_geo_program = None
            self._edge_vao = None
            self._edge_vbo = None
            self._shader_compiled = False
            self._geo_shader_compiled = False
            self._gl_context_available = False
            self._mvp_matrix = None
            self._edge_color = [0.2, 0.7, 1.0]
            self._base_edge_color = [0.35, 0.35, 0.35]
            self._vao_persistent = False
            self._last_positions_hash = None

    def get_edge_highlight_shader_status(self) -> Dict[str, Any]:
        self._ensure_shader_state()
        status = {
            "shader_sources_ready": True,
            "vertex_shader": self._EDGE_VERT_SHADER.strip(),
            "fragment_shader": self._EDGE_FRAG_SHADER.strip(),
            "geometry_shader": self._EDGE_GEO_SHADER.strip(),
            "compiled": self._shader_compiled,
            "geo_shader_compiled": self._geo_shader_compiled,
            "gl_context_available": self._gl_context_available,
            "highlight_edges_enabled": self.highlight_edges,
            "line_width": self.line_width,
            "highlight_line_width": self.highlight_line_width,
            "screen_space_line_width": self.screen_space_line_width,
            "uses_qopenglwidget": _BaseWidget is not object and "QOpenGLWidget" in str(_BaseWidget),
            "constant_width_lines_available": self._geo_shader_compiled and self.screen_space_line_width,
        }
        if hasattr(self, "_last_edge_draw_data"):
            prepared = dict(self._last_edge_draw_data)
            prepared.pop("positions", None)
            prepared.pop("base_positions", None)
            prepared.pop("selection_positions", None)
            status["last_paint_prepared"] = prepared
        status["mvp_set"] = self._mvp_matrix is not None
        status["vao_persistent"] = getattr(self, "_vao_persistent", False)
        status["edge_color"] = list(getattr(self, "_edge_color", [0.2, 0.7, 1.0]))
        status["base_edge_color"] = list(getattr(self, "_base_edge_color", [0.35, 0.35, 0.35]))
        status["multi_pass_edge_colors"] = True
        return status

    def set_mvp_matrix(self, matrix) -> None:
        self._ensure_shader_state()
        try:
            import numpy as np
            arr = np.asarray(matrix, dtype=float).flatten()
            if arr.size != 16:
                raise ValueError("MVP matrix must contain exactly 16 elements")
            self._mvp_matrix = arr.tolist()
        except Exception:
            flat = list(matrix)
            if len(flat) == 16:
                self._mvp_matrix = [float(x) for x in flat]

    def set_edge_color(self, r: float, g: float, b: float) -> None:
        self._ensure_shader_state()
        self._edge_color = [max(0.0, min(1.0, float(r))), max(0.0, min(1.0, float(g))), max(0.0, min(1.0, float(b)))]

    def set_base_edge_color(self, r: float, g: float, b: float) -> None:
        self._ensure_shader_state()
        self._base_edge_color = [max(0.0, min(1.0, float(r))), max(0.0, min(1.0, float(g))), max(0.0, min(1.0, float(b)))]

    def initializeGL(self) -> None:
        self._ensure_shader_state()
        try:
            import moderngl
            try:
                ctx = moderngl.create_standalone_context(require=330)
                # Base program (GL_LINES + glLineWidth fallback)
                self._edge_program = ctx.program(
                    vertex_shader=self._EDGE_VERT_SHADER,
                    fragment_shader=self._EDGE_FRAG_SHADER,
                )
                self._shader_compiled = True
                # Optional geometry-shader program for constant-width lines
                try:
                    self._edge_geo_program = ctx.program(
                        vertex_shader=self._EDGE_VERT_SHADER,
                        geometry_shader=self._EDGE_GEO_SHADER,
                        fragment_shader=self._EDGE_FRAG_SHADER,
                    )
                    self._geo_shader_compiled = True
                except Exception:
                    self._edge_geo_program = None
                    self._geo_shader_compiled = False
                self._gl_context_available = True
                ctx.release()
            except Exception:
                self._shader_compiled = False
                self._geo_shader_compiled = False
                self._gl_context_available = False
        except Exception:
            self._shader_compiled = False
            self._geo_shader_compiled = False
            self._gl_context_available = False

    def paintGL(self) -> None:
        self._ensure_shader_state()
        draw_data = self.get_edge_draw_data()
        self._last_edge_draw_data = draw_data
        if not self.highlight_edges:
            return
        self._issue_edge_draw(draw_data)

    def _issue_edge_draw(self, draw_data: Dict[str, Any]) -> None:
        base_positions = draw_data.get("base_positions") or []
        selection_positions = draw_data.get("selection_positions") or []
        if not base_positions and not selection_positions:
            base_positions = draw_data.get("positions") or []
        total_vertices = (len(base_positions) + len(selection_positions)) // 3
        draw_data["draw_attempted"] = False
        draw_data["draw_issued"] = False
        draw_data["base_pass_issued"] = False
        draw_data["selection_pass_issued"] = False
        draw_data["mvp_uploaded"] = False
        draw_data["color_uploaded"] = False
        draw_data["passes"] = 0
        draw_data["used_geometry_shader"] = False
        self._last_edge_draw_data = draw_data
        if total_vertices < 2 or not self._shader_compiled:
            return
        draw_data["draw_attempted"] = True
        use_geo = (
            self.screen_space_line_width
            and getattr(self, "_geo_shader_compiled", False)
            and getattr(self, "_edge_geo_program", None) is not None
        )
        try:
            from OpenGL.GL import (
                glGenBuffers, glGenVertexArrays, glBindVertexArray, glBindBuffer,
                glBufferData, glEnableVertexAttribArray, glVertexAttribPointer,
                glUseProgram, glDrawArrays, glLineWidth, glUniformMatrix4fv,
                glUniform3fv, glUniform1f, glUniform2f, glGetUniformLocation,
                GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_LINES, GL_FLOAT, GL_FALSE,
            )
            import ctypes
            import numpy as np
            if not hasattr(self, "_edge_vbo") or self._edge_vbo is None:
                self._edge_vbo = glGenBuffers(1)
                self._edge_vao = glGenVertexArrays(1)
                self._vao_persistent = True
            glBindVertexArray(self._edge_vao)
            glBindBuffer(GL_ARRAY_BUFFER, self._edge_vbo)
            prog = self._edge_geo_program if use_geo else self._edge_program
            prog_id = None
            if prog is not None and hasattr(prog, "glo"):
                prog_id = prog.glo
                glUseProgram(prog_id)
            elif isinstance(prog, int):
                prog_id = prog
                glUseProgram(prog_id)
            if prog_id is not None and self._mvp_matrix is not None:
                try:
                    loc = glGetUniformLocation(prog_id, "mvp")
                    if loc >= 0:
                        glUniformMatrix4fv(loc, 1, GL_FALSE, np.asarray(self._mvp_matrix, dtype=np.float32))
                        draw_data["mvp_uploaded"] = True
                except Exception:
                    pass
            if use_geo and prog_id is not None:
                try:
                    # Default viewport size if not known; real size comes from widget
                    vp_w = float(getattr(self, "width", lambda: 800)() if callable(getattr(self, "width", None)) else 800)
                    vp_h = float(getattr(self, "height", lambda: 600)() if callable(getattr(self, "height", None)) else 600)
                    loc_w = glGetUniformLocation(prog_id, "u_line_width")
                    loc_vp = glGetUniformLocation(prog_id, "u_viewport")
                    if loc_vp >= 0:
                        glUniform2f(loc_vp, vp_w, vp_h)
                    # width uploaded per pass below
                    draw_data["used_geometry_shader"] = True
                except Exception:
                    use_geo = False
            def _draw_pass(positions, color, width, pass_name: str) -> bool:
                if len(positions) < 6:
                    return False
                arr = np.asarray(positions, dtype=np.float32)
                glBufferData(GL_ARRAY_BUFFER, arr.nbytes, arr, GL_STATIC_DRAW)
                glEnableVertexAttribArray(0)
                glVertexAttribPointer(0, 3, GL_FLOAT, False, 0, ctypes.c_void_p(0))
                if prog_id is not None:
                    try:
                        loc = glGetUniformLocation(prog_id, "edge_color")
                        if loc >= 0:
                            glUniform3fv(loc, 1, np.asarray(color, dtype=np.float32))
                            draw_data["color_uploaded"] = True
                    except Exception:
                        pass
                    if use_geo:
                        try:
                            loc_w = glGetUniformLocation(prog_id, "u_line_width")
                            if loc_w >= 0:
                                glUniform1f(loc_w, float(width))
                        except Exception:
                            pass
                if not use_geo:
                    try:
                        glLineWidth(float(width))
                    except Exception:
                        pass
                glDrawArrays(GL_LINES, 0, len(positions) // 3)
                return True
            base_color = draw_data.get("base_edge_color") or getattr(self, "_base_edge_color", [0.35, 0.35, 0.35])
            sel_color = draw_data.get("selection_edge_color") or getattr(self, "_edge_color", [0.2, 0.7, 1.0])
            if _draw_pass(base_positions, base_color, float(draw_data.get("line_width") or self.line_width), "base"):
                draw_data["base_pass_issued"] = True
                draw_data["passes"] += 1
            if _draw_pass(selection_positions, sel_color, float(draw_data.get("highlight_line_width") or self.highlight_line_width), "selection"):
                draw_data["selection_pass_issued"] = True
                draw_data["passes"] += 1
            draw_data["draw_issued"] = draw_data["passes"] > 0
            draw_data["vao_persistent"] = True
        except Exception:
            draw_data["draw_issued"] = False
        finally:
            self._last_edge_draw_data = draw_data

    def update(self) -> None:
        if _HAS_QT and hasattr(super(), "update"):
            try:
                super().update()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Camera (headless-safe)
# ---------------------------------------------------------------------------

class Camera:
    """Simple orbit / pan / zoom camera."""

    def __init__(self) -> None:
        self.target = np.array([0.0, 0.0, 0.0], dtype=np.float64)
        self.distance = 200.0
        self.azimuth = 45.0   # degrees
        self.elevation = 30.0 # degrees

    def orbit(self, daz: float, delv: float) -> None:
        self.azimuth = (self.azimuth + float(daz)) % 360.0
        self.elevation = max(-89.0, min(89.0, self.elevation + float(delv)))

    def pan(self, dx: float, dy: float) -> None:
        # Screen-space pan scaled by distance
        scale = max(0.001, self.distance) * 0.002
        # Approximate right / up vectors from angles
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        right = np.array([math.cos(az), 0.0, -math.sin(az)], dtype=np.float64)
        up = np.array([
            -math.sin(az) * math.sin(el),
            math.cos(el),
            -math.cos(az) * math.sin(el),
        ], dtype=np.float64)
        self.target = self.target + right * (-dx * scale) + up * (dy * scale)

    def zoom(self, delta: float) -> None:
        # Positive delta zooms out
        factor = 1.0 + float(delta) * 0.001
        self.distance = max(1.0, min(10000.0, self.distance * factor))

    def get_eye(self) -> np.ndarray:
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        x = self.distance * math.cos(el) * math.sin(az)
        y = self.distance * math.sin(el)
        z = self.distance * math.cos(el) * math.cos(az)
        return self.target + np.array([x, y, z], dtype=np.float64)


def hex_to_rgb(hex_color: str) -> tuple:
    """Convert #RRGGBB / #RGB / RRGGBB to (r, g, b) in 0..1. Fallback white."""
    if not hex_color or not isinstance(hex_color, str):
        return (1.0, 1.0, 1.0)
    s = hex_color.strip().lstrip("#")
    try:
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        if len(s) != 6:
            return (1.0, 1.0, 1.0)
        r = int(s[0:2], 16) / 255.0
        g = int(s[2:4], 16) / 255.0
        b = int(s[4:6], 16) / 255.0
        return (r, g, b)
    except Exception:
        return (1.0, 1.0, 1.0)


class ViewportMaterial:
    """Lightweight material descriptor for the viewport."""

    def __init__(self, name: str = "Default", color=(0.7, 0.7, 0.7), alpha: float = 1.0):
        self.name = name
        self.color = tuple(color)
        self.alpha = float(alpha)

    @classmethod
    def from_material_dict(cls, d: dict) -> "ViewportMaterial":
        name = str(d.get("name") or "Material")
        col = d.get("color", "#b0b0b0")
        if isinstance(col, str):
            color = hex_to_rgb(col)
        else:
            color = tuple(col) if col else (0.7, 0.7, 0.7)
        return cls(name=name, color=color, alpha=1.0)

    def to_dict(self) -> dict:
        return {"name": self.name, "color": list(self.color), "alpha": self.alpha}


def generate_ring_points(center, normal, radius: float = 1.0, segments: int = 16):
    """Points of a circle in the plane perpendicular to normal."""
    center = np.asarray(center, dtype=np.float64)
    normal = np.asarray(normal, dtype=np.float64)
    nlen = np.linalg.norm(normal)
    if nlen < 1e-12:
        normal = np.array([0.0, 1.0, 0.0])
    else:
        normal = normal / nlen
    # Build orthonormal basis
    if abs(normal[1]) < 0.9:
        tmp = np.array([0.0, 1.0, 0.0])
    else:
        tmp = np.array([1.0, 0.0, 0.0])
    u = np.cross(normal, tmp)
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    pts = []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        p = center + radius * (math.cos(a) * u + math.sin(a) * v)
        pts.append(p.astype(np.float32))
    return pts


def generate_arrow_base_points(tip, shaft, radius: float = 0.2, segments: int = 4):
    """Points of a small circle at the tip, perpendicular to shaft (for arrow head base)."""
    tip = np.asarray(tip, dtype=np.float64)
    shaft = np.asarray(shaft, dtype=np.float64)
    return generate_ring_points(tip, shaft, radius=radius, segments=segments)


# Re-export picking helpers so tests can import them from viewport
try:
    from .viewport_picking import (
        hit_test_nearest_edge,
        hit_test_nearest_face,
        hit_test_edges_along_ray,
        hit_test_faces_along_ray,
    )
except Exception:
    def hit_test_nearest_edge(*a, **k):
        return None
    def hit_test_nearest_face(*a, **k):
        return None
    def hit_test_edges_along_ray(*a, **k):
        return []
    def hit_test_faces_along_ray(*a, **k):
        return []


def hit_test_gizmo_axis(ray_o, ray_d, origin, axes, mode: str = "translate"):
    """Improved gizmo axis hit test supporting translate tips and rotate rings."""
    ray_o = np.asarray(ray_o, dtype=np.float64)
    ray_d = np.asarray(ray_d, dtype=np.float64)
    origin = np.asarray(origin, dtype=np.float64)
    dn = np.linalg.norm(ray_d)
    if dn < 1e-12:
        return None
    ray_d = ray_d / dn
    best = None
    best_d = float("inf")
    for i, axis in enumerate(axes):
        axis = np.asarray(axis, dtype=np.float64)
        if mode == "rotate":
            # Approximate ring in plane perpendicular to axis, radius ~1.2
            n = axis / (np.linalg.norm(axis) + 1e-12)
            # Distance from ray to plane through origin with normal n
            denom = float(np.dot(ray_d, n))
            if abs(denom) < 1e-8:
                continue
            t = float(np.dot(origin - ray_o, n)) / denom
            if t < 0:
                continue
            hit = ray_o + t * ray_d
            r = float(np.linalg.norm(hit - origin))
            # Prefer rings around radius 1.0-1.5
            if 0.8 <= r <= 2.0:
                d = abs(r - 1.2)
                if d < best_d:
                    best_d = d
                    best = i
        else:
            # Translate: check distance to tip
            tip = origin + axis
            # Closest point on ray to tip
            t = float(np.dot(tip - ray_o, ray_d))
            if t < 0:
                t = 0.0
            closest = ray_o + t * ray_d
            d = float(np.linalg.norm(tip - closest))
            if d < 1.0 and d < best_d:
                best_d = d
                best = i
    return best
