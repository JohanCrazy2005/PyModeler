"""2D parametric Sketch data model.

Validated against schemas/sketch.schema.json.
Supports points, lines, circles, arcs, constraints, and dimensions.
"""

from __future__ import annotations

import json
import math
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import jsonschema
from jsonschema import Draft202012Validator

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_SKETCH_SCHEMA_PATH = _SCHEMA_DIR / "sketch.schema.json"

with open(_SKETCH_SCHEMA_PATH, encoding="utf-8") as f:
    SKETCH_SCHEMA = json.load(f)

_SKETCH_VALIDATOR = Draft202012Validator(SKETCH_SCHEMA)


class SketchValidationError(ValueError):
    """Raised when Sketch data fails schema validation."""


def validate_sketch_data(data: dict) -> None:
    errors = sorted(_SKETCH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise SketchValidationError("Sketch schema validation failed:\n" + "\n".join(messages))


def _new_id(prefix: str = "ent") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


class Sketch:
    """Parametric 2D sketch on a plane."""

    def __init__(
        self,
        name: str = "Sketch",
        entities: Optional[List[dict]] = None,
        constraints: Optional[List[dict]] = None,
        dimensions: Optional[List[dict]] = None,
        plane: Optional[dict] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("sketch")
        self.name = name
        self.entities: List[dict] = entities or []
        self.constraints: List[dict] = constraints or []
        self.dimensions: List[dict] = dimensions or []
        self.plane = plane or {
            "origin": [0.0, 0.0, 0.0],
            "x_axis": [1.0, 0.0, 0.0],
            "y_axis": [0.0, 1.0, 0.0],
        }
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "entities": self.entities,
            "constraints": self.constraints,
            "dimensions": self.dimensions,
            "plane": self.plane,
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
            entities=data.get("entities", []),
            constraints=data.get("constraints", []),
            dimensions=data.get("dimensions", []),
            plane=data.get("plane"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def add_point(self, x: float, y: float, fixed: bool = False) -> str:
        eid = _new_id("pt")
        self.entities.append({
            "id": eid,
            "type": "point",
            "x": float(x),
            "y": float(y),
            "fixed": bool(fixed),
            "construction": False,
        })
        self.validate()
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
        self.validate()
        return eid

    def add_circle(self, center: str, radius: float, construction: bool = False) -> str:
        eid = _new_id("cir")
        self.entities.append({
            "id": eid,
            "type": "circle",
            "center": center,
            "radius": float(radius),
            "construction": bool(construction),
        })
        self.validate()
        return eid

    def add_arc(
        self,
        center: str,
        radius: float,
        start_angle: float,
        end_angle: float,
        construction: bool = False,
    ) -> str:
        eid = _new_id("arc")
        self.entities.append({
            "id": eid,
            "type": "arc",
            "center": center,
            "radius": float(radius),
            "start_angle": float(start_angle),
            "end_angle": float(end_angle),
            "construction": bool(construction),
        })
        self.validate()
        return eid

    def add_length_dimension(self, entity_id: str, value: float | str) -> str:
        did = _new_id("dim")
        self.dimensions.append({
            "id": did,
            "type": "length",
            "value": value,
            "entities": [entity_id],
            "driven": False,
        })
        self.validate()
        return did

    def add_radius_dimension(self, entity_id: str, value: float | str) -> str:
        did = _new_id("dim")
        self.dimensions.append({
            "id": did,
            "type": "radius",
            "value": value,
            "entities": [entity_id],
            "driven": False,
        })
        self.validate()
        return did

    def add_diameter_dimension(self, entity_id: str, value: float | str) -> str:
        did = _new_id("dim")
        self.dimensions.append({
            "id": did,
            "type": "diameter",
            "value": value,
            "entities": [entity_id],
            "driven": False,
        })
        self.validate()
        return did

    def entity_ids_by_type(self, etype: str) -> List[str]:
        return [e["id"] for e in self.entities if e.get("type") == etype]

    def __repr__(self) -> str:
        return f"<Sketch id={self.id!r} name={self.name!r} entities={len(self.entities)}>"


def create_rectangle_sketch(
    width: float = 10.0,
    height: float = 5.0,
    name: str = "Rectangle",
    origin_x: float = 0.0,
    origin_y: float = 0.0,
) -> Sketch:
    """Create a simple rectangle sketch with points, lines, and basic dimensions."""
    sk = Sketch(name=name)
    p1 = sk.add_point(origin_x, origin_y)
    p2 = sk.add_point(origin_x + width, origin_y)
    p3 = sk.add_point(origin_x + width, origin_y + height)
    p4 = sk.add_point(origin_x, origin_y + height)
    sk.add_line(p1, p2)
    sk.add_line(p2, p3)
    sk.add_line(p3, p4)
    sk.add_line(p4, p1)
    sk.constraints.append({
        "id": _new_id("con"),
        "type": "horizontal",
        "entities": [p1, p2],
    })
    sk.constraints.append({
        "id": _new_id("con"),
        "type": "vertical",
        "entities": [p2, p3],
    })
    sk.add_length_dimension(sk.entity_ids_by_type("line")[0], width)
    sk.add_length_dimension(sk.entity_ids_by_type("line")[1], height)
    return sk


def create_sketch_on_plane(plane: dict, name: str = "Sketch") -> Sketch:
    """Create an empty sketch on the given plane definition."""
    return Sketch(name=name, plane=plane)


def plane_from_face(mesh: Any, face_index: int) -> dict:
    """Derive a sketch plane from a mesh face.

    Returns a plane dict with origin, x_axis, y_axis.
    """
    import numpy as np

    if not hasattr(mesh, "faces") or face_index < 0 or face_index >= len(mesh.faces):
        raise ValueError(f"Invalid face index {face_index}")
    face = mesh.faces[face_index]
    if len(face) < 3:
        raise ValueError("Face must have at least 3 vertices")
    verts = np.asarray(mesh.vertices, dtype=float)
    p0 = verts[face[0]]
    p1 = verts[face[1]]
    p2 = verts[face[2]]
    x_axis = p1 - p0
    norm = np.linalg.norm(x_axis)
    if norm < 1e-8:
        raise ValueError("Degenerate face edge")
    x_axis = x_axis / norm
    edge2 = p2 - p0
    normal = np.cross(x_axis, edge2)
    nlen = np.linalg.norm(normal)
    if nlen < 1e-8:
        raise ValueError("Degenerate face")
    normal = normal / nlen
    y_axis = np.cross(normal, x_axis)
    y_axis = y_axis / (np.linalg.norm(y_axis) or 1.0)
    return {
        "origin": p0.tolist(),
        "x_axis": x_axis.tolist(),
        "y_axis": y_axis.tolist(),
    }


def extract_simple_profiles(sketch: Sketch) -> List[dict]:
    """Extract closed profiles (polygons and circles) from a sketch.

    Returns a list of profile dicts:
      - {"type": "polygon", "points": [(x,y), ...], "holes": [[(x,y),...], ...]}
      - {"type": "circle", "center": (cx,cy), "radius": float}

    Detects closed line loops, near-full arcs as circles, discretizes partial
    arcs into polygon points, and assigns nested polygons as holes of the
    containing outer profile (largest first).
    """
    import math
    from collections import defaultdict

    points = {
        e["id"]: (float(e["x"]), float(e["y"]))
        for e in sketch.entities
        if e.get("type") == "point"
    }
    lines = [e for e in sketch.entities if e.get("type") == "line" and not e.get("construction")]
    circles = [e for e in sketch.entities if e.get("type") == "circle" and not e.get("construction")]
    arcs = [e for e in sketch.entities if e.get("type") == "arc" and not e.get("construction")]

    profiles: List[dict] = []

    # Circles
    for c in circles:
        cid = c.get("center")
        if cid in points:
            profiles.append({
                "type": "circle",
                "center": points[cid],
                "radius": float(c.get("radius", 1.0)),
            })

    # Near-full arcs as circles
    for a in arcs:
        sa = float(a.get("start_angle", 0.0))
        ea = float(a.get("end_angle", 0.0))
        sweep = abs(ea - sa)
        if sweep >= 359.0:
            cid = a.get("center")
            if cid in points:
                profiles.append({
                    "type": "circle",
                    "center": points[cid],
                    "radius": float(a.get("radius", 1.0)),
                })

    # Build line + arc graph for closed polygons
    adj: Dict[str, List[str]] = defaultdict(list)
    for ln in lines:
        sp = ln.get("start_point")
        ep = ln.get("end_point")
        if sp in points and ep in points and sp != ep:
            adj[sp].append(ep)
            adj[ep].append(sp)

    # Treat partial arcs as edges between their endpoint points (if they exist or are close)
    arc_discretizations = {}
    for a in arcs:
        sa = float(a.get("start_angle", 0.0))
        ea = float(a.get("end_angle", 0.0))
        sweep = abs(ea - sa)
        if sweep >= 359.0:
            continue
        cid = a.get("center")
        if cid not in points:
            continue
        r = float(a.get("radius", 1.0))
        cx, cy = points[cid]
        # Compute exact endpoint coordinates
        import math
        start_pt = (cx + r * math.cos(math.radians(sa)), cy + r * math.sin(math.radians(sa)))
        end_pt = (cx + r * math.cos(math.radians(ea)), cy + r * math.sin(math.radians(ea)))
        # Find or create matching point ids
        def _find_or_add(pt):
            for pid, coord in points.items():
                if math.hypot(coord[0]-pt[0], coord[1]-pt[1]) < 0.1:
                    return pid
            # synthetic
            sid = f"arcpt_{len(points)}"
            points[sid] = pt
            return sid
        spid = _find_or_add(start_pt)
        epid = _find_or_add(end_pt)
        if spid != epid:
            adj[spid].append(epid)
            adj[epid].append(spid)
            # store discretization for later replacement
            steps = max(8, int(sweep / 15))
            arc_pts = []
            for i in range(steps + 1):
                ang = math.radians(sa + (ea - sa) * i / max(1, steps))
                arc_pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
            arc_discretizations[(spid, epid)] = arc_pts
            arc_discretizations[(epid, spid)] = list(reversed(arc_pts))

    visited_pts = set()
    polygons: List[List[tuple]] = []

    def _trace_loop(start: str) -> Optional[List[tuple]]:
        path_ids = [start]
        prev = None
        curr = start
        while True:
            neighbors = [n for n in adj[curr] if n != prev]
            if not neighbors:
                return None
            nxt = None
            for n in neighbors:
                if n not in visited_pts or n == start:
                    nxt = n
                    break
            if nxt is None:
                nxt = neighbors[0]
            if nxt == start and len(path_ids) >= 3:
                # expand path with arc discretizations
                expanded = []
                for i in range(len(path_ids)):
                    a = path_ids[i]
                    b = path_ids[(i+1) % len(path_ids)]
                    if (a, b) in arc_discretizations:
                        expanded.extend(arc_discretizations[(a, b)][:-1])
                    else:
                        expanded.append(points[a])
                return expanded
            if nxt in path_ids:
                return None
            path_ids.append(nxt)
            prev = curr
            curr = nxt
            if len(path_ids) > 200:
                return None

    for pt in list(adj.keys()):
        if pt in visited_pts:
            continue
        if len(adj[pt]) >= 2:
            loop = _trace_loop(pt)
            if loop and len(loop) >= 3:
                polygons.append(loop)
                for pid, _ in zip([k for k,v in points.items() if v in loop], loop):
                    # mark roughly
                    pass
                visited_pts.update(pid for pid, coord in points.items() if coord in loop)

    # (arcs are now incorporated via the graph above)

    # Assign nesting: largest is outer, contained ones become holes
    def _point_in_poly(pt: tuple, poly: List[tuple]) -> bool:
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

    poly_infos = []
    for pts in polygons:
        area = _polygon_area(pts)
        if area > 1e-6:
            poly_infos.append({"points": pts, "area": area, "holes": []})

    poly_infos.sort(key=lambda p: p["area"], reverse=True)
    used = set()
    for i, outer in enumerate(poly_infos):
        if i in used:
            continue
        for j, inner in enumerate(poly_infos):
            if i == j or j in used:
                continue
            # Test centroid of inner inside outer
            cx = sum(p[0] for p in inner["points"]) / len(inner["points"])
            cy = sum(p[1] for p in inner["points"]) / len(inner["points"])
            if _point_in_poly((cx, cy), outer["points"]):
                outer["holes"].append(inner["points"])
                used.add(j)
        profiles.append({
            "type": "polygon",
            "points": outer["points"],
            "holes": outer["holes"],
        })

    return profiles


def extract_profile_segments(sketch: Sketch) -> List[dict]:
    """Extract profile segments for toolpaths."""
    points = {e["id"]: (float(e["x"]), float(e["y"])) for e in sketch.entities if e.get("type") == "point"}
    segments = []
    for e in sketch.entities:
        if e.get("construction"):
            continue
        et = e.get("type")
        if et == "line":
            sp = points.get(e.get("start_point"))
            ep = points.get(e.get("end_point"))
            if sp and ep:
                segments.append({"type": "line", "start": sp, "end": ep})
        elif et == "arc":
            center_pt = points.get(e.get("center"))
            if center_pt is None:
                continue
            r = float(e.get("radius", 1.0))
            sa = float(e.get("start_angle", 0.0))
            ea = float(e.get("end_angle", 90.0))
            import math
            sx = center_pt[0] + r * math.cos(math.radians(sa))
            sy = center_pt[1] + r * math.sin(math.radians(sa))
            ex = center_pt[0] + r * math.cos(math.radians(ea))
            ey = center_pt[1] + r * math.sin(math.radians(ea))
            segments.append({
                "type": "arc",
                "start": (sx, sy),
                "end": (ex, ey),
                "center": center_pt,
                "radius": r,
                "start_angle": sa,
                "end_angle": ea,
            })
    if not segments:
        return []
    from collections import defaultdict
    def _key(pt):
        return (round(pt[0], 6), round(pt[1], 6))
    adj = defaultdict(list)
    for i, seg in enumerate(segments):
        adj[_key(seg["start"])].append(i)
        adj[_key(seg["end"])].append(i)
    visited = set()
    profiles = []
    for start_idx in range(len(segments)):
        if start_idx in visited:
            continue
        stack = [start_idx]
        component = []
        while stack:
            idx = stack.pop()
            if idx in visited:
                continue
            visited.add(idx)
            component.append(idx)
            seg = segments[idx]
            for k in (_key(seg["start"]), _key(seg["end"])):
                for nei in adj[k]:
                    if nei not in visited:
                        stack.append(nei)
        if component:
            ordered = [segments[i] for i in sorted(component)]
            profiles.append({"segments": ordered, "closed": True})
    return profiles if profiles else [{"segments": segments, "closed": True}]


def circle_from_3points(p1: tuple, p2: tuple, p3: tuple) -> Optional[tuple]:
    """Compute circle center and radius from three points. Returns (cx, cy, r) or None."""
    import numpy as np
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    a = x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2)
    if abs(a) < 1e-10:
        return None
    b = (x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)
    c = (x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)
    cx = -b / (2 * a)
    cy = -c / (2 * a)
    r = math.hypot(cx - x1, cy - y1)
    return (cx, cy, r)


def _polygon_area(points: List[tuple]) -> float:
    """Shoelace formula for polygon area."""
    if len(points) < 3:
        return 0.0
    area = 0.0
    n = len(points)
    for i in range(n):
        j = (i + 1) % n
        area += points[i][0] * points[j][1]
        area -= points[j][0] * points[i][1]
    return abs(area) / 2.0


def extract_open_polyline(sketch: Sketch, entity_ids: Optional[List[str]] = None) -> List[List[float]]:
    """Extract an open polyline from sketch line entities, transformed to world coordinates."""
    import numpy as np
    from collections import defaultdict

    points_2d = {
        e["id"]: (float(e["x"]), float(e["y"]))
        for e in sketch.entities
        if e.get("type") == "point"
    }
    lines = [
        e for e in sketch.entities
        if e.get("type") == "line" and not e.get("construction", False)
    ]
    if entity_ids is not None:
        eid_set = set(entity_ids)
        lines = [e for e in lines if e.get("id") in eid_set]
    if len(lines) < 1 or not points_2d:
        return []

    adj: Dict[str, List[str]] = defaultdict(list)
    for ln in lines:
        sp = ln.get("start_point")
        ep = ln.get("end_point")
        if sp in points_2d and ep in points_2d and sp != ep:
            adj[sp].append(ep)
            adj[ep].append(sp)

    ends = [p for p, neigh in adj.items() if len(neigh) == 1]
    if len(ends) != 2:
        return []

    start = ends[0]
    path_ids = [start]
    prev = None
    curr = start
    visited = set([start])
    while True:
        neighbors = [n for n in adj[curr] if n != prev and n not in visited]
        if not neighbors:
            break
        next_p = neighbors[0]
        path_ids.append(next_p)
        visited.add(next_p)
        prev = curr
        curr = next_p

    if len(path_ids) < 2:
        return []

    plane = sketch.plane or {
        "origin": [0.0, 0.0, 0.0],
        "x_axis": [1.0, 0.0, 0.0],
        "y_axis": [0.0, 1.0, 0.0],
    }
    origin = np.asarray(plane.get("origin", [0.0, 0.0, 0.0]), dtype=float)
    x_axis = np.asarray(plane.get("x_axis", [1.0, 0.0, 0.0]), dtype=float)
    y_axis = np.asarray(plane.get("y_axis", [0.0, 1.0, 0.0]), dtype=float)
    x_norm = np.linalg.norm(x_axis) or 1.0
    y_norm = np.linalg.norm(y_axis) or 1.0
    x_axis = x_axis / x_norm
    y_axis = y_axis / y_norm

    pts_3d: List[List[float]] = []
    for pid in path_ids:
        x, y = points_2d[pid]
        pt = origin + x * x_axis + y * y_axis
        pts_3d.append([float(pt[0]), float(pt[1]), float(pt[2])])
    return pts_3d


def extract_polyline_from_mesh_edges(mesh, edge_indices: List[int]) -> List[List[float]]:
    """Extract an open polyline from selected mesh edges (face edges)."""
    from .mesh import Mesh
    from collections import defaultdict
    import numpy as np

    if not isinstance(mesh, Mesh) or not edge_indices:
        return []
    verts = np.asarray(mesh.vertices, dtype=float)
    edges_set = set()
    for face in mesh.faces:
        n = len(face)
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges_set.add((min(a, b), max(a, b)))
    unique_edges = sorted(edges_set)
    selected = []
    for idx in edge_indices:
        if 0 <= idx < len(unique_edges):
            selected.append(unique_edges[idx])
    if len(selected) < 1:
        return []

    adj: Dict[int, List[int]] = defaultdict(list)
    for a, b in selected:
        adj[a].append(b)
        adj[b].append(a)

    ends = [v for v, neigh in adj.items() if len(neigh) == 1]
    # Simple closed loop: every selected vertex has degree 2 and forms a single cycle
    if len(ends) == 0 and len(selected) >= 3:
        degrees_ok = all(len(neigh) == 2 for neigh in adj.values())
        if degrees_ok and len(adj) == len(selected):
            start = next(iter(adj))
            path = [start]
            prev = None
            curr = start
            visited = {start}
            while True:
                neighbors = [n for n in adj[curr] if n != prev]
                if not neighbors:
                    break
                next_v = neighbors[0]
                if next_v == start and len(path) >= 3:
                    # closed successfully
                    break
                if next_v in visited:
                    break
                path.append(next_v)
                visited.add(next_v)
                prev = curr
                curr = next_v
            if len(path) >= 3 and len(visited) == len(adj):
                return [verts[i].tolist() for i in path]
        return []

    if len(ends) != 2 and len(selected) > 1:
        return []
    if len(selected) == 1:
        a, b = selected[0]
        return [verts[a].tolist(), verts[b].tolist()]

    start = ends[0]
    path = [start]
    prev = None
    curr = start
    visited = {start}
    while True:
        neighbors = [n for n in adj[curr] if n != prev and n not in visited]
        if not neighbors:
            break
        next_v = neighbors[0]
        path.append(next_v)
        visited.add(next_v)
        prev = curr
        curr = next_v
    if len(path) < 2:
        return []
    return [verts[i].tolist() for i in path]


def extract_face_loop_polyline(
    mesh,
    face_index: int,
    open_path: bool = True,
    break_edge: Optional[int] = None,
) -> List[List[float]]:
    """Extract an ordered polyline from the boundary of a single mesh face.

    Returns list of [x, y, z] points following the face vertex order.
    When open_path is True (default), the loop is returned without repeating
    the first vertex at the end (suitable for ContourFlange open polyline).
    When open_path is False, the first vertex is appended again to close the loop.

    Optional break_edge (0-based index of the edge to open at) rotates the
    vertex sequence so the open path starts immediately after that edge.
    For a face with N vertices the edges are 0..N-1; breaking at edge k
    yields an open path starting at vertex (k+1) mod N and ending at vertex k.
    Ignored (or treated as no break) when open_path is False or the index is
    out of range.

    Returns empty list on invalid face index or degenerate face.
    """
    from .mesh import Mesh
    import numpy as np

    if not isinstance(mesh, Mesh):
        return []
    if face_index < 0 or face_index >= len(mesh.faces):
        return []
    face = mesh.faces[face_index]
    if len(face) < 3:
        return []
    verts = np.asarray(mesh.vertices, dtype=float)
    pts: List[List[float]] = []
    for vi in face:
        if vi < 0 or vi >= len(verts):
            return []
        pts.append(verts[vi].tolist())
    n = len(pts)
    if break_edge is not None and open_path and 0 <= break_edge < n:
        # Rotate so path starts at the vertex after the break edge
        start = (break_edge + 1) % n
        pts = pts[start:] + pts[:start]
    if not open_path and pts:
        pts.append(pts[0][:])
    return pts


def find_face_edge_index(mesh, face_index: int, unique_edge_index: int) -> Optional[int]:
    """Map a unique mesh edge index to the sequential edge index on a face.

    Unique edges are the sorted list of (min, max) vertex pairs produced by
    extract_unique_edges (same order used by viewport edge selection).

    Returns the 0-based index of the matching sequential edge on the face
    (suitable as break_edge for extract_face_loop_polyline), or None if the
    edge does not belong to the face or indices are invalid.
    """
    from .mesh import Mesh
    from pymodeler.render.viewport import extract_unique_edges

    if not isinstance(mesh, Mesh):
        return None
    if face_index < 0 or face_index >= len(mesh.faces):
        return None
    face = mesh.faces[face_index]
    if len(face) < 3:
        return None
    unique = extract_unique_edges(mesh.faces)
    if unique_edge_index < 0 or unique_edge_index >= len(unique):
        return None
    va, vb = unique[unique_edge_index]
    n = len(face)
    for i in range(n):
        a, b = face[i], face[(i + 1) % n]
        if {a, b} == {va, vb}:
            return i
    return None


def edge_geometry_from_selection(mesh, edge_indices: List[int]) -> Optional[dict]:
    """Extract length, start point, direction and polyline from selected mesh edge(s).

    For a single edge, simple open chain, or simple closed loop accepted by
    extract_polyline_from_mesh_edges, returns a dict with:
      - length: float (path / perimeter length in mm, sum of segments; includes closing edge when closed)
      - start: list[float]  (first vertex)
      - direction: list[float]  (unit vector of the first segment)
      - polyline: list[list[float]]  (ordered points along the chain; does not repeat start when closed)
      - closed: bool  (True for simple closed loops)

    Returns None if no usable edge/chain can be extracted.
    """
    pts = extract_polyline_from_mesh_edges(mesh, edge_indices)
    if len(pts) < 2:
        return None
    import math
    start = list(pts[0])
    # Detect closed loop: extract returns open points for a cycle (no repeated start)
    # and the selection formed a pure cycle.
    closed = False
    if len(pts) >= 3:
        # Cheap check: if the selected edges form a cycle we already returned a path of unique verts
        # We mark closed when the path length (unique verts) equals the number of selected edges
        # and first/last are connected (guaranteed by the extractor for cycles).
        from collections import defaultdict
        # Re-use the same unique-edge list to know selection size
        from pymodeler.render.viewport import extract_unique_edges
        unique = extract_unique_edges(mesh.faces)
        selected_count = sum(1 for i in edge_indices if 0 <= i < len(unique))
        if selected_count == len(pts):
            closed = True

    # Path length (sum of segment lengths). Include closing segment for closed loops.
    length = 0.0
    n = len(pts)
    segs = n if closed else n - 1
    for i in range(segs):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        dz = b[2] - a[2]
        length += math.sqrt(dx*dx + dy*dy + dz*dz)
    if length < 1e-6:
        return None
    # Direction of first segment
    end0 = list(pts[1])
    dx = end0[0] - start[0]
    dy = end0[1] - start[1]
    dz = end0[2] - start[2]
    mag = math.sqrt(dx*dx + dy*dy + dz*dz) or 1.0
    direction = [dx / mag, dy / mag, dz / mag]
    return {
        "length": length,
        "start": start,
        "direction": direction,
        "polyline": [list(p) for p in pts],
        "closed": closed,
    }


def edge_geometries_from_selection(mesh, edge_indices: List[int]) -> List[dict]:
    """Group selected mesh edges into connected components and return geometry for each usable chain/loop.

    Returns a list of geometry dicts (same structure as edge_geometry_from_selection).
    Disconnected edges produce independent results. Empty list if nothing usable.
    """
    from collections import defaultdict
    from pymodeler.render.viewport import extract_unique_edges

    if not edge_indices:
        return []
    unique = extract_unique_edges(mesh.faces)
    valid = [i for i in edge_indices if 0 <= i < len(unique)]
    if not valid:
        return []

    # Build adjacency for connected components
    adj = defaultdict(list)
    for idx in valid:
        a, b = unique[idx]
        adj[a].append(b)
        adj[b].append(a)

    visited = set()
    components = []
    for start in list(adj.keys()):
        if start in visited:
            continue
        # BFS / DFS for component
        stack = [start]
        comp_verts = set()
        while stack:
            v = stack.pop()
            if v in visited:
                continue
            visited.add(v)
            comp_verts.add(v)
            for nei in adj[v]:
                if nei not in visited:
                    stack.append(nei)
        # Collect edges belonging to this component
        comp_edges = []
        for idx in valid:
            a, b = unique[idx]
            if a in comp_verts and b in comp_verts:
                comp_edges.append(idx)
        if comp_edges:
            components.append(comp_edges)

    results = []
    for comp in components:
        geom = edge_geometry_from_selection(mesh, comp)
        if geom:
            results.append(geom)
    return results
