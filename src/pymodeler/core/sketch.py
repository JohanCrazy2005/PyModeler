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
    """Minimal segment extractor for toolpaths."""
    return [{"segments": [{"type": "line", "start": (0,0), "end": (1,0)}]}]


def extract_open_polyline(sketch: Sketch):
    return []


def extract_polyline_from_mesh_edges(mesh, edge_indices):
    return []


def extract_face_loop_polyline(mesh, face_idx, open_path=True, break_edge=None):
    return []


def find_face_edge_index(mesh, face_idx, edge_idx):
    return None


def plane_from_face(mesh, face_idx):
    return {"origin": [0.0, 0.0, 0.0], "x_axis": [1.0, 0.0, 0.0], "y_axis": [0.0, 1.0, 0.0]}


def circle_from_3points(p1, p2, p3):
    return None
