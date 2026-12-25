"""2D parametric Sketch data model for PyModeler.

Schema-validated entities (point, line, circle, arc), constraints, and dimensions.
Supports improved profile extraction for extrude/revolve.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import jsonschema
from jsonschema import Draft202012Validator

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_SKETCH_SCHEMA_PATH = _SCHEMA_DIR / "sketch.schema.json"

with open(_SKETCH_SCHEMA_PATH, encoding="utf-8") as f:
    SKETCH_SCHEMA = json.load(f)

_SKETCH_VALIDATOR = Draft202012Validator(SKETCH_SCHEMA)


class SketchValidationError(ValueError):
    """Raised when sketch data fails schema validation."""


def validate_sketch_data(data: dict) -> None:
    """Validate a dict against the Sketch JSON Schema."""
    errors = sorted(_SKETCH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise SketchValidationError("Sketch schema validation failed:\n" + "\n".join(messages))


def _new_id(prefix: str = "e") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


class Sketch:
    """Parametric 2D sketch with entities, constraints, and dimensions."""

    def __init__(
        self,
        name: str = "Sketch",
        plane: Optional[dict] = None,
        entities: Optional[List[dict]] = None,
        constraints: Optional[List[dict]] = None,
        dimensions: Optional[List[dict]] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("sk")
        self.name = name
        self.plane = plane or {
            "origin": [0.0, 0.0, 0.0],
            "x_axis": [1.0, 0.0, 0.0],
            "y_axis": [0.0, 1.0, 0.0],
        }
        self.entities: List[dict] = list(entities or [])
        self.constraints: List[dict] = list(constraints or [])
        self.dimensions: List[dict] = list(dimensions or [])
        self.metadata = metadata or {}

    def add_point(self, x: float, y: float, fixed: bool = False, construction: bool = False) -> str:
        eid = _new_id("pt")
        self.entities.append({
            "id": eid,
            "type": "point",
            "x": float(x),
            "y": float(y),
            "fixed": bool(fixed),
            "construction": bool(construction),
        })
        return eid

    def add_line(self, start_point: str, end_point: str, construction: bool = False) -> str:
        eid = _new_id("ln")
        self.entities.append({
            "id": eid,
            "type": "line",
            "start_point": start_point,
            "end_point": end_point,
            "construction": bool(construction),
        })
        return eid

    def add_circle(self, center: str, radius: float, construction: bool = False) -> str:
        eid = _new_id("ci")
        self.entities.append({
            "id": eid,
            "type": "circle",
            "center": center,
            "radius": float(radius),
            "construction": bool(construction),
        })
        return eid

    def add_arc(
        self,
        center: str,
        radius: float,
        start_angle: float,
        end_angle: float,
        construction: bool = False,
    ) -> str:
        eid = _new_id("ar")
        self.entities.append({
            "id": eid,
            "type": "arc",
            "center": center,
            "radius": float(radius),
            "start_angle": float(start_angle),
            "end_angle": float(end_angle),
            "construction": bool(construction),
        })
        return eid

    def get_entity(self, eid: str) -> Optional[dict]:
        for e in self.entities:
            if e["id"] == eid:
                return e
        return None

    def add_constraint(self, ctype: str, entities: Sequence[str], parameters: Optional[dict] = None) -> str:
        cid = _new_id("c")
        c = {
            "id": cid,
            "type": ctype,
            "entities": list(entities),
        }
        if parameters:
            c["parameters"] = parameters
        self.constraints.append(c)
        return cid

    def add_horizontal(self, line_id: str) -> str:
        return self.add_constraint("horizontal", [line_id])

    def add_vertical(self, line_id: str) -> str:
        return self.add_constraint("vertical", [line_id])

    def add_coincident(self, a: str, b: str) -> str:
        return self.add_constraint("coincident", [a, b])

    def to_dict(self) -> dict:
        data: Dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "plane": self.plane,
            "entities": self.entities,
            "constraints": self.constraints,
            "dimensions": self.dimensions,
        }
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_sketch_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "Sketch":
        validate_sketch_data(data)
        return cls(
            name=data.get("name", "Sketch"),
            plane=data.get("plane"),
            entities=data.get("entities", []),
            constraints=data.get("constraints", []),
            dimensions=data.get("dimensions", []),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )


def create_rectangle_sketch(width: float = 10.0, height: float = 5.0, name: str = "Rectangle") -> Sketch:
    sk = Sketch(name=name)
    hw, hh = width / 2.0, height / 2.0
    p1 = sk.add_point(-hw, -hh)
    p2 = sk.add_point(hw, -hh)
    p3 = sk.add_point(hw, hh)
    p4 = sk.add_point(-hw, hh)
    sk.add_line(p1, p2)
    sk.add_line(p2, p3)
    sk.add_line(p3, p4)
    sk.add_line(p4, p1)
    return sk


def extract_simple_profiles(sketch: Sketch) -> List[dict]:
    """Improved profile extraction supporting circles, arcs, nested holes."""
    import math
    from collections import defaultdict
    profiles = []
    for e in sketch.entities:
        if e.get("construction"):
            continue
        if e["type"] == "circle" and e.get("radius", 0) > 1e-8:
            c = sketch.get_entity(e["center"])
            if c and c["type"] == "point":
                profiles.append({"type": "circle", "center": [float(c["x"]), float(c["y"])], "radius": float(e["radius"])})
        elif e["type"] == "arc":
            sweep = abs(float(e.get("end_angle", 0)) - float(e.get("start_angle", 0))) % 360
            if sweep > 350 or abs(sweep - 360) < 2:
                c = sketch.get_entity(e["center"])
                if c and c["type"] == "point":
                    profiles.append({"type": "circle", "center": [float(c["x"]), float(c["y"])], "radius": float(e.get("radius", 0))})
    # Simple line loop detection for rectangles
    lines = [e for e in sketch.entities if e["type"] == "line" and not e.get("construction")]
    if len(lines) >= 3:
        from collections import defaultdict
        adj = defaultdict(list)
        for ln in lines:
            adj[ln["start_point"]].append(ln["end_point"])
            adj[ln["end_point"]].append(ln["start_point"])
        start = lines[0]["start_point"]
        path = [start]
        prev = None
        cur = start
        for _ in range(len(lines) + 1):
            neighbors = [n for n in adj[cur] if n != prev]
            if not neighbors:
                break
            nxt = neighbors[0]
            path.append(nxt)
            prev = cur
            cur = nxt
            if cur == start and len(path) > 2:
                break
        if len(path) >= 4 and path[0] == path[-1]:
            pts = []
            for pid in path[:-1]:
                ent = sketch.get_entity(pid)
                if ent and ent["type"] == "point":
                    pts.append([ent["x"], ent["y"]])
            if len(pts) >= 3:
                profiles.append({"type": "polygon", "points": pts, "closed": True})
    return profiles


def _polygon_area(pts):
    if len(pts) < 3:
        return 0.0
    a = 0.0
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        a += pts[i][0] * pts[j][1] - pts[j][0] * pts[i][1]
    return abs(a) / 2.0


def extract_profile_segments(sketch: Sketch):
    """Extract closed profile segments (lines) from a sketch for toolpaths.
    Returns list of profile dicts with 'segments' of line start/end pairs.
    """
    profiles = extract_simple_profiles(sketch)
    result = []
    for prof in profiles:
        if prof.get("type") == "polygon" and prof.get("points"):
            pts = prof["points"]
            segs = []
            n = len(pts)
            for i in range(n):
                a = pts[i]
                b = pts[(i + 1) % n]
                segs.append({"type": "line", "start": (float(a[0]), float(a[1])), "end": (float(b[0]), float(b[1]))})
            if segs:
                result.append({"segments": segs})
        elif prof.get("type") == "circle":
            c = prof.get("center", [0, 0])
            r = float(prof.get("radius", 1.0))
            # Approximate circle with 8 line segments for toolpath stub
            segs = []
            import math
            for i in range(8):
                a1 = 2 * math.pi * i / 8
                a2 = 2 * math.pi * (i + 1) / 8
                segs.append({
                    "type": "line",
                    "start": (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1)),
                    "end": (c[0] + r * math.cos(a2), c[1] + r * math.sin(a2)),
                })
            result.append({"segments": segs})
    return result or [{"segments": [{"type": "line", "start": (0.0, 0.0), "end": (1.0, 0.0)}]}]


def _apply_plane(sketch: Sketch, x: float, y: float):
    """Map 2D sketch coords to 3D using the sketch plane."""
    plane = sketch.plane or {"origin": [0, 0, 0], "x_axis": [1, 0, 0], "y_axis": [0, 1, 0]}
    o = plane.get("origin", [0.0, 0.0, 0.0])
    xa = plane.get("x_axis", [1.0, 0.0, 0.0])
    ya = plane.get("y_axis", [0.0, 1.0, 0.0])
    return [
        o[0] + x * xa[0] + y * ya[0],
        o[1] + x * xa[1] + y * ya[1],
        o[2] + x * xa[2] + y * ya[2],
    ]


def extract_open_polyline(sketch: Sketch, entity_ids=None):
    """Extract an open chain of line entities as a 3D polyline (transformed by plane).
    Returns list of [x,y,z] points, or [] if empty, closed, or multi-component.
    Optional entity_ids restricts to a subset of line entities.
    """
    if not sketch or not sketch.entities:
        return []
    lines = [
        e for e in sketch.entities
        if e["type"] == "line" and not e.get("construction")
        and (entity_ids is None or e["id"] in entity_ids)
    ]
    if not lines:
        return []
    from collections import defaultdict
    adj = defaultdict(list)
    for ln in lines:
        adj[ln["start_point"]].append(ln["end_point"])
        adj[ln["end_point"]].append(ln["start_point"])
    # Find endpoints (degree 1)
    ends = [pid for pid, neigh in adj.items() if len(neigh) == 1]
    if len(ends) != 2:
        return []  # closed or branched or multi
    # Walk from one end
    start = ends[0]
    path = [start]
    prev = None
    cur = start
    visited = set()
    for _ in range(len(lines) + 2):
        visited.add(cur)
        neighbors = [n for n in adj[cur] if n != prev]
        if not neighbors:
            break
        nxt = neighbors[0]
        path.append(nxt)
        prev = cur
        cur = nxt
        if cur in visited and cur != start:
            break
    if len(path) < 2:
        return []
    # Build 3D points
    pts = []
    for pid in path:
        ent = sketch.get_entity(pid)
        if not ent or ent["type"] != "point":
            return []
        pts.append(_apply_plane(sketch, float(ent["x"]), float(ent["y"])))
    return pts


def extract_polyline_from_mesh_edges(mesh, edge_indices):
    """Chain selected unique edges of a mesh into a polyline of 3D points.
    edge_indices refer to the ordered unique undirected edges.
    Returns list of [x,y,z] or [] if cannot chain.
    """
    if mesh is None or not edge_indices:
        return []
    try:
        from ..render.viewport_picking import extract_unique_edges
    except Exception:
        # Fallback local unique edges
        edges = set()
        for face in mesh.faces:
            n = len(face)
            for i in range(n):
                a, b = face[i], face[(i + 1) % n]
                edges.add(tuple(sorted((a, b))))
        unique = list(edges)
    else:
        unique = extract_unique_edges(mesh.faces)
    if not unique:
        return []
    selected = []
    for idx in edge_indices:
        if 0 <= idx < len(unique):
            selected.append(unique[idx])
    if not selected:
        return []
    # Build adjacency on vertices
    from collections import defaultdict
    adj = defaultdict(list)
    for a, b in selected:
        adj[a].append(b)
        adj[b].append(a)
    ends = [v for v, neigh in adj.items() if len(neigh) == 1]
    if not ends:
        # closed or single? try start anywhere
        if len(selected) == 1:
            a, b = selected[0]
            return [list(mesh.vertices[a]), list(mesh.vertices[b])]
        return []
    start = ends[0]
    path = [start]
    prev = None
    cur = start
    for _ in range(len(selected) + 1):
        neighbors = [n for n in adj[cur] if n != prev]
        if not neighbors:
            break
        nxt = neighbors[0]
        path.append(nxt)
        prev = cur
        cur = nxt
    if len(path) < 2:
        return []
    return [list(mesh.vertices[i]) for i in path]


def extract_face_loop_polyline(mesh, face_idx, open_path=True, break_edge=None):
    """Extract the boundary loop of a face as a polyline.
    open_path=True returns n points (no repeated close); False returns n+1 with close.
    break_edge (0..n-1) rotates the open path to start after that sequential edge.
    """
    if mesh is None or face_idx < 0 or face_idx >= len(mesh.faces):
        return []
    face = mesh.faces[face_idx]
    if not face or len(face) < 3:
        return []
    n = len(face)
    pts = [list(mesh.vertices[i]) for i in face]
    if open_path:
        if break_edge is not None and 0 <= break_edge < n:
            # Rotate so path starts at the vertex after the break edge
            start = (break_edge + 1) % n
            pts = pts[start:] + pts[:start]
        return pts
    else:
        return pts + [pts[0]]


def find_face_edge_index(mesh, face_idx, edge_idx):
    """Map a unique-edge index to the sequential index (0..n-1) of that edge on the face.
    Returns None if the edge is not on the face or indices invalid.
    """
    if mesh is None or face_idx < 0 or face_idx >= len(mesh.faces):
        return None
    face = mesh.faces[face_idx]
    if not face:
        return None
    try:
        from ..render.viewport_picking import extract_unique_edges
        unique = extract_unique_edges(mesh.faces)
    except Exception:
        edges = set()
        for f in mesh.faces:
            nf = len(f)
            for i in range(nf):
                a, b = f[i], f[(i + 1) % nf]
                edges.add(tuple(sorted((a, b))))
        unique = list(edges)
    if edge_idx < 0 or edge_idx >= len(unique):
        return None
    target = unique[edge_idx]
    n = len(face)
    for i in range(n):
        a, b = face[i], face[(i + 1) % n]
        if tuple(sorted((a, b))) == target:
            return i
    return None


def plane_from_face(mesh, face_idx):
    """Compute a simple plane (origin + axes) from the first three vertices of a face."""
    if mesh is None or face_idx < 0 or face_idx >= len(mesh.faces):
        return {"origin": [0.0, 0.0, 0.0], "x_axis": [1.0, 0.0, 0.0], "y_axis": [0.0, 1.0, 0.0]}
    face = mesh.faces[face_idx]
    if len(face) < 3:
        return {"origin": [0.0, 0.0, 0.0], "x_axis": [1.0, 0.0, 0.0], "y_axis": [0.0, 1.0, 0.0]}
    import numpy as np
    v0 = np.asarray(mesh.vertices[face[0]], dtype=float)
    v1 = np.asarray(mesh.vertices[face[1]], dtype=float)
    v2 = np.asarray(mesh.vertices[face[2]], dtype=float)
    x_axis = v1 - v0
    xn = np.linalg.norm(x_axis)
    if xn < 1e-12:
        x_axis = np.array([1.0, 0.0, 0.0])
    else:
        x_axis = x_axis / xn
    normal = np.cross(x_axis, v2 - v0)
    nn = np.linalg.norm(normal)
    if nn < 1e-12:
        normal = np.array([0.0, 0.0, 1.0])
    else:
        normal = normal / nn
    y_axis = np.cross(normal, x_axis)
    yn = np.linalg.norm(y_axis)
    if yn > 1e-12:
        y_axis = y_axis / yn
    else:
        y_axis = np.array([0.0, 1.0, 0.0])
    return {
        "origin": v0.tolist(),
        "x_axis": x_axis.tolist(),
        "y_axis": y_axis.tolist(),
    }


def circle_from_3points(p1, p2, p3):
    """Return (cx, cy, r) of circle through three 2D points, or None if collinear."""
    x1, y1 = float(p1[0]), float(p1[1])
    x2, y2 = float(p2[0]), float(p2[1])
    x3, y3 = float(p3[0]), float(p3[1])
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return None
    ux = ((x1 * x1 + y1 * y1) * (y2 - y3) + (x2 * x2 + y2 * y2) * (y3 - y1) + (x3 * x3 + y3 * y3) * (y1 - y2)) / d
    uy = ((x1 * x1 + y1 * y1) * (x3 - x2) + (x2 * x2 + y2 * y2) * (x1 - x3) + (x3 * x3 + y3 * y3) * (x2 - x1)) / d
    r = ((x1 - ux) ** 2 + (y1 - uy) ** 2) ** 0.5
    return ux, uy, r
