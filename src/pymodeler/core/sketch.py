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

    def add_parallel(self, a: str, b: str) -> str:
        return self.add_constraint("parallel", [a, b])

    def add_perpendicular(self, a: str, b: str) -> str:
        return self.add_constraint("perpendicular", [a, b])

    def add_equal(self, a: str, b: str) -> str:
        return self.add_constraint("equal", [a, b])

    def add_midpoint(self, point: str, line: str) -> str:
        return self.add_constraint("midpoint", [point, line])

    def add_collinear(self, *entities: str) -> str:
        return self.add_constraint("collinear", list(entities))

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


def extract_simple_profiles(sketch: Sketch) -> List[dict]:
    """Extract simple closed profiles (rectangles / line loops) from a sketch.

    Returns a list of profile dicts with type 'polygon' and 'points'.
    """
    # Collect lines
    lines = [e for e in sketch.entities if e["type"] == "line"]
    if len(lines) < 3:
        return []
    # Build adjacency
    from collections import defaultdict
    adj: Dict[str, List[str]] = defaultdict(list)
    for ln in lines:
        adj[ln["start_point"]].append(ln["end_point"])
        adj[ln["end_point"]].append(ln["start_point"])
    # Find a cycle starting from first line
    if not lines:
        return []
    start = lines[0]["start_point"]
    path = [start]
    prev = None
    cur = start
    visited_edges = set()
    for _ in range(len(lines) + 1):
        neighbors = [n for n in adj[cur] if n != prev]
        if not neighbors:
            break
        nxt = neighbors[0]
        edge = tuple(sorted([cur, nxt]))
        if edge in visited_edges:
            break
        visited_edges.add(edge)
        path.append(nxt)
        prev = cur
        cur = nxt
        if cur == start and len(path) > 2:
            break
    if len(path) < 4 or path[0] != path[-1]:
        return []
    # Build point list
    pts = []
    for pid in path[:-1]:
        ent = sketch.get_entity(pid)
        if ent and ent["type"] == "point":
            pts.append([ent["x"], ent["y"]])
    if len(pts) >= 3:
        return [{"type": "polygon", "points": pts, "closed": True}]
    return []


# ---------------------------------------------------------------------------
# Helper extractors used by UI (minimal working stubs that do not raise)
# ---------------------------------------------------------------------------

def extract_open_polyline(sketch: Sketch) -> List[List[float]]:
    """Extract an open chain of line points if present."""
    lines = [e for e in sketch.entities if e["type"] == "line"]
    if not lines:
        return []
    # Simple: just return start/end of first few lines in order (not a full chain)
    pts = []
    for ln in lines[:4]:
        sp = sketch.get_entity(ln["start_point"])
        ep = sketch.get_entity(ln["end_point"])
        if sp and "x" in sp:
            pts.append([sp["x"], sp["y"], 0.0])
        if ep and "x" in ep:
            pts.append([ep["x"], ep["y"], 0.0])
    # dedupe consecutive
    out = []
    for p in pts:
        if not out or p != out[-1]:
            out.append(p)
    return out


def extract_polyline_from_mesh_edges(mesh: Any, edge_indices: Sequence[int]) -> List[List[float]]:
    """Minimal stub: returns empty list (real implementation would walk mesh edges)."""
    return []


def extract_face_loop_polyline(mesh: Any, face_idx: int, open_path: bool = True, break_edge: Optional[int] = None) -> List[List[float]]:
    """Minimal stub."""
    return []


def find_face_edge_index(mesh: Any, face_idx: int, edge_idx: int) -> Optional[int]:
    """Minimal stub."""
    return None


def plane_from_face(mesh: Any, face_idx: int) -> dict:
    """Minimal plane from face (assumes XY if mesh data unavailable)."""
    return {
        "origin": [0.0, 0.0, 0.0],
        "x_axis": [1.0, 0.0, 0.0],
        "y_axis": [0.0, 1.0, 0.0],
    }


def circle_from_3points(p1: Sequence[float], p2: Sequence[float], p3: Sequence[float]) -> Optional[dict]:
    """Minimal stub for 3-point circle (returns None if degenerate)."""
    return None
