"""Base Flange feature for sheet metal.

Creates a thin solid by extruding a closed sketch profile by the sheet
thickness obtained from a SheetMetalRule (or an explicit thickness).
Uses the existing ExtrudeFeature mesh generation path.
"""
from __future__ import annotations

from typing import Any, Optional

from .features_core_a import (
    FeatureValidationError,
    _new_id,
    _resolve_value,
    _validate,
)
from .mesh import Mesh
from .sketch import Sketch
from .sheet_metal import create_default_sheet_metal_rules, SheetMetalRuleStore

# Load schema once
from pathlib import Path
import json
from jsonschema import Draft202012Validator

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
with open(_SCHEMA_DIR / "flange.schema.json", encoding="utf-8") as f:
    FLANGE_SCHEMA = json.load(f)
_FLANGE_VALIDATOR = Draft202012Validator(FLANGE_SCHEMA)


def validate_flange_data(data: dict) -> None:
    _validate(_FLANGE_VALIDATOR, data, "Flange")


class BaseFlangeFeature:
    """Sheet-metal base flange driven by a closed sketch profile."""

    def __init__(
        self,
        sketch_id: str,
        rule_name: Optional[str] = None,
        thickness: Optional[float | str] = None,
        name: str = "Base Flange",
        direction=None,
        operation: str = "new",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
        rule_store: Optional[SheetMetalRuleStore] = None,
    ):
        self.id = id or _new_id("flange")
        self.type = "flange"
        self.name = name
        self.sketch_id = sketch_id
        self.rule_name = rule_name
        self.thickness = thickness
        self.direction = direction
        self.operation = operation
        self.metadata = metadata or {}
        self._rule_store = rule_store or create_default_sheet_metal_rules()
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "sketch_id": self.sketch_id,
            "operation": self.operation,
        }
        if self.rule_name:
            data["rule_name"] = self.rule_name
        if self.thickness is not None:
            data["thickness"] = self.thickness
        if self.direction is not None:
            data["direction"] = self.direction
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_flange_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict, rule_store: Optional[SheetMetalRuleStore] = None) -> "BaseFlangeFeature":
        validate_flange_data(data)
        return cls(
            sketch_id=data["sketch_id"],
            rule_name=data.get("rule_name"),
            thickness=data.get("thickness"),
            name=data.get("name", "Base Flange"),
            direction=data.get("direction"),
            operation=data.get("operation", "new"),
            metadata=data.get("metadata"),
            id=data.get("id"),
            rule_store=rule_store,
        )

    def resolved_thickness(self, parameters=None) -> float:
        """Return the sheet thickness (explicit override or from rule)."""
        if self.thickness is not None:
            return _resolve_value(self.thickness, parameters, 1.0)
        if self.rule_name:
            rule = self._rule_store.get_rule(self.rule_name)
            if rule:
                return float(rule["thickness"])
        # Fallback default
        return 1.0

    def generate_mesh(self, sketch: Sketch, parameters=None) -> Mesh:
        """Generate the flange solid by extruding the sketch profile by thickness.

        Uses a simple closed polygon extracted from the sketch (compatible with
        the current extract_simple_profiles stub).
        """
        thick = self.resolved_thickness(parameters)
        if thick <= 0:
            raise FeatureValidationError("Flange thickness must be positive")
        from .sketch import extract_simple_profiles
        profiles = extract_simple_profiles(sketch)
        if not profiles:
            from .mesh import create_cube
            return create_cube(size=thick, name=self.id)
        # profiles is List[List[tuple]]; take the first (and typically only) polygon
        points = profiles[0]
        if len(points) < 3:
            from .mesh import create_cube
            return create_cube(size=thick, name=self.id)
        return self._extrude_polygon(points, thick, 0.0)

    def _extrude_polygon(self, points, dist, offset):
        n = len(points)
        verts = [[x, y, offset] for x, y in points] + [[x, y, offset + dist] for x, y in points]
        faces = [list(range(n)), list(range(n, 2 * n))[::-1]]
        for i in range(n):
            j = (i + 1) % n
            faces.append([i, j, j + n, i + n])
        return Mesh(vertices=verts, faces=faces, name=self.id)


# Edge flange schema
with open(_SCHEMA_DIR / "edge_flange.schema.json", encoding="utf-8") as f:
    EDGE_FLANGE_SCHEMA = json.load(f)
_EDGE_FLANGE_VALIDATOR = Draft202012Validator(EDGE_FLANGE_SCHEMA)


def validate_edge_flange_data(data: dict) -> None:
    _validate(_EDGE_FLANGE_VALIDATOR, data, "EdgeFlange")


class EdgeFlangeFeature:
    """Sheet-metal edge flange: extends a straight edge by distance at an angle.

    Mesh core: produces a thin rectangular solid whose long side lies on the
    given edge and whose width is the flange distance, rotated by the bend angle.
    Thickness comes from a SheetMetalRule or explicit override.
    """

    def __init__(
        self,
        edge_start: list,
        edge_end: list,
        distance: float | str,
        angle_deg: float | str = 90.0,
        rule_name: Optional[str] = None,
        thickness: Optional[float | str] = None,
        name: str = "Edge Flange",
        operation: str = "join",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
        rule_store: Optional[SheetMetalRuleStore] = None,
    ):
        self.id = id or _new_id("edge_flange")
        self.type = "edge_flange"
        self.name = name
        self.edge_start = list(edge_start)
        self.edge_end = list(edge_end)
        self.distance = distance
        self.angle_deg = angle_deg
        self.rule_name = rule_name
        self.thickness = thickness
        self.operation = operation
        self.metadata = metadata or {}
        self._rule_store = rule_store or create_default_sheet_metal_rules()
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "edge_start": self.edge_start,
            "edge_end": self.edge_end,
            "distance": self.distance,
            "operation": self.operation,
        }
        if self.angle_deg != 90.0:
            data["angle_deg"] = self.angle_deg
        if self.rule_name:
            data["rule_name"] = self.rule_name
        if self.thickness is not None:
            data["thickness"] = self.thickness
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_edge_flange_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict, rule_store: Optional[SheetMetalRuleStore] = None) -> "EdgeFlangeFeature":
        validate_edge_flange_data(data)
        return cls(
            edge_start=data["edge_start"],
            edge_end=data["edge_end"],
            distance=data["distance"],
            angle_deg=data.get("angle_deg", 90.0),
            rule_name=data.get("rule_name"),
            thickness=data.get("thickness"),
            name=data.get("name", "Edge Flange"),
            operation=data.get("operation", "join"),
            metadata=data.get("metadata"),
            id=data.get("id"),
            rule_store=rule_store,
        )

    def resolved_thickness(self, parameters=None) -> float:
        if self.thickness is not None:
            return _resolve_value(self.thickness, parameters, 1.0)
        if self.rule_name:
            rule = self._rule_store.get_rule(self.rule_name)
            if rule:
                return float(rule["thickness"])
        return 1.0

    def resolved_distance(self, parameters=None) -> float:
        return _resolve_value(self.distance, parameters, 10.0)

    def resolved_angle(self, parameters=None) -> float:
        return _resolve_value(self.angle_deg, parameters, 90.0)

    def generate_mesh(self, parameters=None) -> Mesh:
        """Generate a thin rectangular flange solid attached to the edge."""
        import math

        thick = self.resolved_thickness(parameters)
        dist = self.resolved_distance(parameters)
        angle = math.radians(self.resolved_angle(parameters))
        if thick <= 0 or dist <= 0:
            raise FeatureValidationError("Edge flange thickness and distance must be positive")

        p0 = self.edge_start
        p1 = self.edge_end
        dx = p1[0] - p0[0]
        dy = p1[1] - p0[1]
        dz = p1[2] - p0[2]
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        if length < 1e-8:
            from .mesh import create_cube
            return create_cube(size=thick, name=self.id)

        # Local frame: X along edge, Y in the flange direction (rotated by angle from world Z)
        # For simplicity the flange is extruded in a plane perpendicular to the edge
        # starting from the edge and bent by angle around the edge axis.
        ux, uy, uz = dx / length, dy / length, dz / length  # unit along edge

        # Choose a stable perpendicular (prefer world Z if not parallel)
        if abs(uz) < 0.9:
            px, py, pz = -uy, ux, 0.0
        else:
            px, py, pz = 1.0, 0.0, 0.0
        plen = math.sqrt(px * px + py * py + pz * pz) or 1.0
        px, py, pz = px / plen, py / plen, pz / plen

        # Rotate the perpendicular by the bend angle around the edge axis
        c, s = math.cos(angle), math.sin(angle)
        # Rodrigues: v' = v cos + (k × v) sin + k (k · v) (1 - cos)
        # k = (ux, uy, uz), v = (px, py, pz)
        kx, ky, kz = ux, uy, uz
        vx, vy, vz = px, py, pz
        kdotv = kx * vx + ky * vy + kz * vz
        cx = ky * vz - kz * vy
        cy = kz * vx - kx * vz
        cz = kx * vy - ky * vx
        rx = vx * c + cx * s + kx * kdotv * (1 - c)
        ry = vy * c + cy * s + ky * kdotv * (1 - c)
        rz = vz * c + cz * s + kz * kdotv * (1 - c)

        # Four corners of the flange mid-plane (before thickness)
        # edge side: p0, p1
        # outer side: p0 + dist * r, p1 + dist * r
        corners = [
            p0,
            p1,
            [p1[0] + dist * rx, p1[1] + dist * ry, p1[2] + dist * rz],
            [p0[0] + dist * rx, p0[1] + dist * ry, p0[2] + dist * rz],
        ]

        # Extrude by thickness along the edge-normal (approx using cross of edge and flange dir)
        # Normal of the flange plane
        nx = uy * rz - uz * ry
        ny = uz * rx - ux * rz
        nz = ux * ry - uy * rx
        nlen = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

        half = thick / 2.0
        verts = []
        for c in corners:
            verts.append([c[0] - half * nx, c[1] - half * ny, c[2] - half * nz])
        for c in corners:
            verts.append([c[0] + half * nx, c[1] + half * ny, c[2] + half * nz])

        faces = [
            [0, 1, 2, 3],          # bottom
            [7, 6, 5, 4],          # top
            [0, 4, 5, 1],
            [1, 5, 6, 2],
            [2, 6, 7, 3],
            [3, 7, 4, 0],
        ]
        return Mesh(vertices=verts, faces=faces, name=self.id)


# Contour flange schema
with open(_SCHEMA_DIR / "contour_flange.schema.json", encoding="utf-8") as f:
    CONTOUR_FLANGE_SCHEMA = json.load(f)
_CONTOUR_FLANGE_VALIDATOR = Draft202012Validator(CONTOUR_FLANGE_SCHEMA)


def validate_contour_flange_data(data: dict) -> None:
    _validate(_CONTOUR_FLANGE_VALIDATOR, data, "ContourFlange")


class ContourFlangeFeature:
    """Sheet-metal contour flange: follows an open polyline with multiple edges.

    Mesh core: produces a thin solid strip by generating an EdgeFlange-style
    rectangular solid for each consecutive segment and combining them.
    Thickness comes from a SheetMetalRule or explicit override. Supports optional per-segment angles.
    """

    def __init__(
        self,
        points: list,
        distance: float | str,
        angle_deg: float | str = 90.0,
        angles_deg: Optional[list] = None,
        rule_name: Optional[str] = None,
        thickness: Optional[float | str] = None,
        name: str = "Contour Flange",
        operation: str = "join",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
        rule_store: Optional[SheetMetalRuleStore] = None,
    ):
        if len(points) < 2:
            raise FeatureValidationError("Contour flange requires at least 2 points")
        self.id = id or _new_id("contour_flange")
        self.type = "contour_flange"
        self.name = name
        self.points = [list(p) for p in points]
        self.distance = distance
        self.angle_deg = angle_deg
        self.angles_deg = list(angles_deg) if angles_deg is not None else None
        self.rule_name = rule_name
        self.thickness = thickness
        self.operation = operation
        self.metadata = metadata or {}
        self._rule_store = rule_store or create_default_sheet_metal_rules()
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "points": self.points,
            "distance": self.distance,
            "operation": self.operation,
        }
        if self.angle_deg != 90.0:
            data["angle_deg"] = self.angle_deg
        if self.angles_deg is not None:
            data["angles_deg"] = self.angles_deg
        if self.rule_name:
            data["rule_name"] = self.rule_name
        if self.thickness is not None:
            data["thickness"] = self.thickness
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_contour_flange_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict, rule_store: Optional[SheetMetalRuleStore] = None) -> "ContourFlangeFeature":
        validate_contour_flange_data(data)
        return cls(
            points=data["points"],
            distance=data["distance"],
            angle_deg=data.get("angle_deg", 90.0),
            angles_deg=data.get("angles_deg"),
            rule_name=data.get("rule_name"),
            thickness=data.get("thickness"),
            name=data.get("name", "Contour Flange"),
            operation=data.get("operation", "join"),
            metadata=data.get("metadata"),
            id=data.get("id"),
            rule_store=rule_store,
        )

    def resolved_thickness(self, parameters=None) -> float:
        if self.thickness is not None:
            return _resolve_value(self.thickness, parameters, 1.0)
        if self.rule_name:
            rule = self._rule_store.get_rule(self.rule_name)
            if rule:
                return float(rule["thickness"])
        return 1.0

    def resolved_distance(self, parameters=None) -> float:
        return _resolve_value(self.distance, parameters, 10.0)

    def resolved_angle(self, parameters=None) -> float:
        return _resolve_value(self.angle_deg, parameters, 90.0)

    def resolved_angle_for_segment(self, index: int, parameters=None) -> float:
        """Return the bend angle for the given segment index (0-based)."""
        if self.angles_deg is not None and 0 <= index < len(self.angles_deg):
            return _resolve_value(self.angles_deg[index], parameters, 90.0)
        return self.resolved_angle(parameters)

    def generate_mesh(self, parameters=None) -> Mesh:
        """Generate combined thin strip meshes for each contour segment."""
        if len(self.points) < 2:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        # Reuse EdgeFlangeFeature for each segment
        segments = []
        n_segments = len(self.points) - 1
        for i in range(n_segments):
            ang = self.resolved_angle_for_segment(i, parameters)
            ef = EdgeFlangeFeature(
                edge_start=self.points[i],
                edge_end=self.points[i + 1],
                distance=self.distance,
                angle_deg=ang,
                thickness=self.resolved_thickness(parameters),
                name=f"{self.name}_seg{i}",
                id=f"{self.id}_seg{i}",
                rule_store=self._rule_store,
            )
            segments.append(ef.generate_mesh(parameters))

        if not segments:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)
        if len(segments) == 1:
            m = segments[0]
            m.name = self.id
            return m
        return self._combine_meshes(segments)

    def generate_flat_pattern(
        self,
        parameters=None,
        bend_radius: float | None = None,
        k_factor: float = 0.33,
        include_reliefs: bool = False,
        relief_width: float = 2.0,
        relief_depth: float = 1.5,
    ) -> dict:
        """Generate a developed flat-pattern strip for the contour flange.

        Straight segment lengths are summed. For each interior corner the
        turning angle is computed and a bend allowance is added using the
        standard formula (BA = (π/180) * |angle| * (R + K * T)).

        Returns a dict compatible with existing flat-pattern DXF helpers:
        {
          "polylines": [[(x, y), ...], ...],   # outline + optional notches
          "total_length": float,               # developed length
          "width": float,                      # flange distance
          "segment_lengths": [float, ...],
          "corner_angles_deg": [float, ...],
          "bend_allowances": [float, ...],
          "notches": [[(x, y), ...], ...]      # only when include_reliefs
        }
        """
        import math
        from .sheet_metal import bend_allowance

        if len(self.points) < 2:
            return {
                "polylines": [],
                "total_length": 0.0,
                "width": 0.0,
                "segment_lengths": [],
                "corner_angles_deg": [],
                "bend_allowances": [],
                "notches": [],
            }

        dist = self.resolved_distance(parameters)
        if dist <= 0:
            raise FeatureValidationError("Contour flange distance must be positive for flat pattern")

        thick = self.resolved_thickness(parameters)
        radius = bend_radius if bend_radius is not None else thick  # default R ≈ T

        # Segment lengths
        segs: list[float] = []
        for i in range(len(self.points) - 1):
            p0 = self.points[i]
            p1 = self.points[i + 1]
            dx = p1[0] - p0[0]
            dy = p1[1] - p0[1]
            dz = p1[2] - p0[2]
            segs.append(math.sqrt(dx * dx + dy * dy + dz * dz))

        # Interior corner turn angles (in the plane of the polyline)
        corner_angles: list[float] = []
        bend_allowances: list[float] = []
        for i in range(1, len(self.points) - 1):
            a = self.points[i - 1]
            b = self.points[i]
            c = self.points[i + 1]
            v1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            v2 = (c[0] - b[0], c[1] - b[1], c[2] - b[2])
            len1 = math.sqrt(sum(x * x for x in v1)) or 1.0
            len2 = math.sqrt(sum(x * x for x in v2)) or 1.0
            u1 = (v1[0] / len1, v1[1] / len1, v1[2] / len1)
            u2 = (v2[0] / len2, v2[1] / len2, v2[2] / len2)
            dot = max(-1.0, min(1.0, sum(u1[j] * u2[j] for j in range(3))))
            ang = math.degrees(math.acos(dot))
            # Prefer exterior / turn angle for sheet-metal (0 = straight)
            turn = 180.0 - ang if ang < 180 else ang - 180.0
            # For typical open polylines we treat the smaller turn as the bend
            turn = min(turn, 180.0 - turn) if False else (180.0 - ang)
            corner_angles.append(turn)
            ba = bend_allowance(thick, radius, turn, k_factor)
            bend_allowances.append(ba)

        total = sum(segs) + sum(bend_allowances)

        # Developed rectangle
        outline = [
            (0.0, 0.0),
            (total, 0.0),
            (total, dist),
            (0.0, dist),
            (0.0, 0.0),
        ]
        polylines = [outline]
        notches: list = []

        if include_reliefs and corner_angles:
            # Place a rectangular notch at each developed corner position
            # Cumulative developed position of each corner
            cum = 0.0
            for i, (seg, ba) in enumerate(zip(segs[:-1], bend_allowances)):
                cum += seg + ba / 2.0  # notch roughly at the middle of the bend zone
                # Simple closed rectangular notch centered on the outer edge (y=dist)
                half_w = relief_width / 2.0
                notch = [
                    (cum - half_w, dist),
                    (cum + half_w, dist),
                    (cum + half_w, dist - relief_depth),
                    (cum - half_w, dist - relief_depth),
                    (cum - half_w, dist),
                ]
                notches.append(notch)
                polylines.append(notch)
                cum += ba / 2.0  # finish the bend zone

        return {
            "polylines": polylines,
            "total_length": total,
            "width": dist,
            "segment_lengths": segs,
            "corner_angles_deg": corner_angles,
            "bend_allowances": bend_allowances,
            "notches": notches,
        }

    def _combine_meshes(self, meshes: list) -> Mesh:
        """Concatenate multiple meshes into one."""
        verts = []
        faces = []
        offset = 0
        for m in meshes:
            for v in m.vertices:
                verts.append(list(v))
            for f in m.faces:
                faces.append([idx + offset for idx in f])
            offset += len(m.vertices)
        return Mesh(vertices=verts, faces=faces, name=self.id)


__all__ = [
    "BaseFlangeFeature",
    "EdgeFlangeFeature",
    "ContourFlangeFeature",
    "validate_flange_data",
    "validate_edge_flange_data",
    "validate_contour_flange_data",
]
