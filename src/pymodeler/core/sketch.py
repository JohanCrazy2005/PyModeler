"""2D parametric Sketch data model for PyModeler.

Schema-validated entities (point, line, circle, arc), constraints, and dimensions.
Supports basic profile extraction and the convenience methods used by the
constraint solver and UI.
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

    # ------------------------------------------------------------------
    # Entity builders
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # Constraints & dimensions (convenience)
    # ------------------------------------------------------------------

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

    def add_equal_radius(self, a: str, b: str) -> str:
        return self.add_constraint("equal_radius", [a, b])

    def add_concentric(self, a: str, b: str) -> str:
        return self.add_constraint("concentric", [a, b])

    def add_tangent(self, a: str, b: str) -> str:
        return self.add_constraint("tangent", [a, b])

    def add_symmetric(self, point_a: str, point_b: str, axis_line: str) -> str:
        """Symmetric constraint: two points mirrored across a line axis."""
        return self.add_constraint("symmetric", [point_a, point_b, axis_line])

    def add_equal_distance(self, a: str, b: str, c: str, d: str) -> str:
        """Equal distance: dist(a,b) == dist(c,d)."""
        return self.add_constraint("equal_distance", [a, b, c, d])

    def add_offset(self, line_a: str, line_b: str, distance: float) -> str:
        """Offset: two lines parallel and separated by fixed distance."""
        return self.add_constraint("offset", [line_a, line_b], parameters={"distance": float(distance)})

    def add_dimension(self, dtype: str, value: float | str, entities: Sequence[str], driven: bool = False) -> str:
        did = _new_id("d")
        self.dimensions.append({
            "id": did,
            "type": dtype,
            "value": value,
            "entities": list(entities),
            "driven": bool(driven),
        })
        return did

    def add_length_dimension(self, line_id: str, value: float | str) -> str:
        return self.add_dimension("length", value, [line_id])

    def add_radius_dimension(self, circle_or_arc: str, value: float | str) -> str:
        return self.add_dimension("radius", value, [circle_or_arc])

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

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
    """Create a simple rectangle sketch (4 points + 4 lines) centered at origin."""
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


def create_sketch_on_plane(plane: dict, name: str = "Sketch") -> Sketch:
    """Create an empty sketch on the given plane definition."""
    return Sketch(name=name, plane=plane)



# (extractors appended below)
def extract_simple_profiles(sketch: Sketch) -> List[dict]:
    """Extract closed profiles (polygons from line/arc loops, circles) from a sketch.

    Supports:
    - Pure circles and near-full arcs as circle profiles.
    - Closed loops composed of lines and arcs; arcs are discretized into intermediate points.
    - Nested holes: smaller polygons contained inside larger ones become holes.
    Returns list of profile dicts. Polygons may have a 'holes' list of point lists.
    """
    import math
    from collections import defaultdict

    if not sketch or not sketch.entities:
        return []

    profiles: List[dict] = []

    # 1. Circles and near-full arcs
    for e in sketch.entities:
        if e.get("construction"):
            continue
        if e["type"] == "circle" and e.get("radius", 0) > 1e-8:
            c = sketch.get_entity(e["center"])
            if c and c["type"] == "point":
                profiles.append({
                    "type": "circle",
                    "center": [float(c["x"]), float(c["y"])],
                    "radius": float(e["radius"]),
                })
        elif e["type"] == "arc":
            sweep = abs(float(e.get("end_angle", 0)) - float(e.get("start_angle", 0))) % 360.0
            if sweep > 350.0 or abs(sweep - 360.0) < 2.0:
                c = sketch.get_entity(e["center"])
                if c and c["type"] == "point":
                    profiles.append({
                        "type": "circle",
                        "center": [float(c["x"]), float(c["y"])],
                        "radius": float(e.get("radius", 0)),
                    })

    # 2. Build graph of line + arc edges between points
    points = {e["id"]: e for e in sketch.entities if e["type"] == "point"}
    lines = [e for e in sketch.entities if e["type"] == "line" and not e.get("construction")]
    arcs = [e for e in sketch.entities if e["type"] == "arc" and not e.get("construction")]

    pos_to_pid: Dict[tuple, str] = {}
    for pid, pt in points.items():
        key = (round(float(pt["x"]), 6), round(float(pt["y"]), 6))
        pos_to_pid[key] = pid

    def find_or_create_point(x: float, y: float) -> str:
        key = (round(x, 6), round(y, 6))
        if key in pos_to_pid:
            return pos_to_pid[key]
        vid = f"v_{len(pos_to_pid)}"
        pos_to_pid[key] = vid
        points[vid] = {"id": vid, "type": "point", "x": x, "y": y}
        return vid

    adj: Dict[str, List[tuple]] = defaultdict(list)

    for ln in lines:
        a, b = ln["start_point"], ln["end_point"]
        if a in points and b in points:
            adj[a].append((b, ("line", None)))
            adj[b].append((a, ("line", None)))

    for arc in arcs:
        c_ent = sketch.get_entity(arc["center"])
        if not c_ent or c_ent["type"] != "point":
            continue
        cx, cy = float(c_ent["x"]), float(c_ent["y"])
        r = float(arc.get("radius", 0))
        if r < 1e-8:
            continue
        sa = math.radians(float(arc.get("start_angle", 0)))
        ea = math.radians(float(arc.get("end_angle", 0)))
        sx = cx + r * math.cos(sa)
        sy = cy + r * math.sin(sa)
        ex = cx + r * math.cos(ea)
        ey = cy + r * math.sin(ea)
        pid_s = find_or_create_point(sx, sy)
        pid_e = find_or_create_point(ex, ey)
        adj[pid_s].append((pid_e, ("arc", arc, True)))
        adj[pid_e].append((pid_s, ("arc", arc, False)))

    # Simple cycle walker
    cycles = []
    used = set()
    for start_pid in list(adj.keys()):
        for neigh, einfo in adj[start_pid]:
            edge_id = (min(start_pid, neigh), max(start_pid, neigh), id(einfo[1]) if einfo[0] == "arc" else 0)
            if edge_id in used:
                continue
            path = [start_pid]
            prev = None
            cur = start_pid
            edge_path = []
            success = False
            for _ in range(len(adj) + 2):
                candidates = [(n, ei) for n, ei in adj[cur] if n != prev]
                if not candidates:
                    break
                nxt, nei = candidates[0]
                path.append(nxt)
                edge_path.append(nei)
                prev = cur
                cur = nxt
                if cur == start_pid and len(path) > 3:
                    success = True
                    break
            if success and len(path) >= 4 and path[0] == path[-1]:
                for i in range(len(path) - 1):
                    a, b = path[i], path[i + 1]
                    used.add((min(a, b), max(a, b), 0))
                cycles.append((path[:-1], edge_path))

    poly_profiles = []
    for pids, edge_infos in cycles:
        pts = []
        for i, pid in enumerate(pids):
            pt = points.get(pid)
            if not pt:
                continue
            pts.append([float(pt["x"]), float(pt["y"])])
            if i < len(edge_infos):
                einfo = edge_infos[i]
                if einfo[0] == "arc":
                    arc = einfo[1]
                    forward = einfo[2]
                    c_ent = sketch.get_entity(arc["center"])
                    if c_ent:
                        cx, cy = float(c_ent["x"]), float(c_ent["y"])
                        r = float(arc.get("radius", 0))
                        sa = math.radians(float(arc.get("start_angle", 0)))
                        ea = math.radians(float(arc.get("end_angle", 0)))
                        if not forward:
                            sa, ea = ea, sa
                        sweep = ea - sa
                        while sweep > math.pi:
                            sweep -= 2 * math.pi
                        while sweep < -math.pi:
                            sweep += 2 * math.pi
                        n_seg = max(8, int(abs(sweep) / (math.pi / 12)))
                        for k in range(1, n_seg):
                            t = k / float(n_seg)
                            ang = sa + t * sweep
                            pts.append([cx + r * math.cos(ang), cy + r * math.sin(ang)])
        if len(pts) >= 3:
            if len(pts) > 1 and abs(pts[0][0] - pts[-1][0]) < 1e-6 and abs(pts[0][1] - pts[-1][1]) < 1e-6:
                pts = pts[:-1]
            if len(pts) >= 3:
                poly_profiles.append({"type": "polygon", "points": pts, "closed": True, "holes": []})

    def polygon_area(pts):
        if len(pts) < 3:
            return 0.0
        a = 0.0
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            a += pts[i][0] * pts[j][1] - pts[j][0] * pts[i][1]
        return abs(a) / 2.0

    def point_in_polygon(pt, poly):
        x, y = pt
        inside = False
        n = len(poly)
        j = n - 1
        for i in range(n):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    poly_profiles.sort(key=lambda p: polygon_area(p["points"]), reverse=True)
    used_as_hole = set()
    for i, outer in enumerate(poly_profiles):
        if i in used_as_hole:
            continue
        for j in range(i + 1, len(poly_profiles)):
            if j in used_as_hole:
                continue
            inner = poly_profiles[j]
            cx = sum(p[0] for p in inner["points"]) / len(inner["points"])
            cy = sum(p[1] for p in inner["points"]) / len(inner["points"])
            if point_in_polygon((cx, cy), outer["points"]):
                outer.setdefault("holes", []).append(inner["points"])
                used_as_hole.add(j)
    top_level = [p for i, p in enumerate(poly_profiles) if i not in used_as_hole]
    profiles.extend(top_level)
    return profiles


def _polygon_area(pts):
    if len(pts) < 3:
        return 0.0
    a = 0.0
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        a += pts[i][0] * pts[j][1] - pts[j][0] * pts[i][1]
    return abs(a) / 2.0


def _apply_plane(sketch: Sketch, x: float, y: float):
    plane = sketch.plane or {"origin": [0.0, 0.0, 0.0], "x_axis": [1.0, 0.0, 0.0], "y_axis": [0.0, 1.0, 0.0]}
    o = plane.get("origin", [0.0, 0.0, 0.0])
    xa = plane.get("x_axis", [1.0, 0.0, 0.0])
    ya = plane.get("y_axis", [0.0, 1.0, 0.0])
    return [
        o[0] + x * xa[0] + y * ya[0],
        o[1] + x * xa[1] + y * ya[1],
        o[2] + x * xa[2] + y * ya[2],
    ]


def extract_open_polyline(sketch: Sketch, entity_ids=None):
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
    ends = [pid for pid, neigh in adj.items() if len(neigh) == 1]
    if len(ends) != 2:
        return []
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
    pts = []
    for pid in path:
        ent = sketch.get_entity(pid)
        if not ent or ent["type"] != "point":
            return []
        pts.append(_apply_plane(sketch, float(ent["x"]), float(ent["y"])))
    return pts


def extract_polyline_from_mesh_edges(mesh, edge_indices):
    if mesh is None or not edge_indices or not getattr(mesh, "vertices", None):
        return []
    try:
        unique = mesh.get_unique_edges()
    except Exception:
        return []
    selected = []
    for ei in edge_indices:
        if 0 <= ei < len(unique):
            selected.append(unique[ei])
    if not selected:
        return []
    from collections import defaultdict
    adj = defaultdict(list)
    for a, b in selected:
        adj[a].append(b)
        adj[b].append(a)
    ends = [v for v, neigh in adj.items() if len(neigh) == 1]
    if len(ends) != 2:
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
    return [list(mesh.vertices[i]) for i in path]


def extract_face_loop_polyline(mesh, face_idx, open_path=True, break_edge=None):
    if mesh is None or not getattr(mesh, "faces", None) or face_idx < 0 or face_idx >= len(mesh.faces):
        return []
    face = list(mesh.faces[face_idx])
    if len(face) < 3:
        return []
    # Rotate so the loop starts after the break_edge (local edge index)
    if open_path and break_edge is not None and 0 <= break_edge < len(face):
        start = (break_edge + 1) % len(face)
        face = face[start:] + face[:start]
    pts = [list(mesh.vertices[vi]) for vi in face]
    if open_path:
        return pts
    return pts + [pts[0]]


def find_face_edge_index(mesh, face_idx, edge_idx):
    if mesh is None or face_idx < 0 or face_idx >= len(getattr(mesh, "faces", [])):
        return None
    # Use the same unique-edge ordering as viewport_picking.extract_unique_edges
    try:
        from pymodeler.render.viewport_picking import extract_unique_edges
        unique = extract_unique_edges(mesh.faces)
    except Exception:
        try:
            unique = mesh.get_unique_edges()
        except Exception:
            return None
    if not (0 <= edge_idx < len(unique)):
        return None
    a, b = unique[edge_idx]
    face = mesh.faces[face_idx]
    n = len(face)
    for i in range(n):
        va, vb = face[i], face[(i + 1) % n]
        if {va, vb} == {a, b}:
            return i
    return None


def plane_from_face(mesh, face_idx):
    if mesh is None or face_idx >= len(getattr(mesh, "faces", [])):
        return {"origin": [0.0, 0.0, 0.0], "x_axis": [1.0, 0.0, 0.0], "y_axis": [0.0, 1.0, 0.0]}
    face = mesh.faces[face_idx]
    if len(face) < 3:
        return {"origin": [0.0, 0.0, 0.0], "x_axis": [1.0, 0.0, 0.0], "y_axis": [0.0, 1.0, 0.0]}
    v0 = mesh.vertices[face[0]]
    v1 = mesh.vertices[face[1]]
    v2 = mesh.vertices[face[2]]
    import math
    e1 = [v1[i] - v0[i] for i in range(3)]
    e2 = [v2[i] - v0[i] for i in range(3)]
    n = [
        e1[1] * e2[2] - e1[2] * e2[1],
        e1[2] * e2[0] - e1[0] * e2[2],
        e1[0] * e2[1] - e1[1] * e2[0],
    ]
    length = math.sqrt(sum(c * c for c in n)) or 1.0
    n = [c / length for c in n]
    elen = math.sqrt(sum(c * c for c in e1)) or 1.0
    xa = [c / elen for c in e1]
    ya = [
        n[1] * xa[2] - n[2] * xa[1],
        n[2] * xa[0] - n[0] * xa[2],
        n[0] * xa[1] - n[1] * xa[0],
    ]
    return {"origin": list(v0), "x_axis": xa, "y_axis": ya}


def circle_from_3points(p1, p2, p3):
    import math
    ax, ay = float(p1[0]), float(p1[1])
    bx, by = float(p2[0]), float(p2[1])
    cx, cy = float(p3[0]), float(p3[1])
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    return {"center": [ux, uy], "radius": r}
