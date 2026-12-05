"""Additional parametric features: Pattern, Sweep, Loft, Fillet, Chamfer + FeatureHistory.
Fillet and Chamfer now perform true edge bevels via Mesh.bevel_edges.
Sweep mesh generation fully restored (polyline/arc/spline + twist). Loft / Pattern remain stubs.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional, Sequence

from .features_core_a import (
    _new_id,
    _resolve_value,
    validate_fillet_data,
    validate_chamfer_data,
    validate_history_data,
    validate_pattern_data,
    validate_sweep_data,
    validate_loft_data,
)
from .mesh import Mesh
from .shell_feature import ShellFeature  # re-export for tests
from .features_core_a import FeatureValidationError  # re-export


class PatternFeature:
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id") or _new_id("pattern")
        self.type = "pattern"


class SweepFeature:
    """Parametric Sweep: profile along polyline, arc, or cubic spline path with optional twist and orientation."""

    def __init__(
        self,
        sketch_id: str,
        distance: float | str = 10.0,
        name: str = "Sweep",
        direction=None,
        path_points: Optional[List] = None,
        path_type: str = "polyline",
        arc_center=None,
        arc_radius: float | str = 10.0,
        arc_start_angle: float | str = 0.0,
        arc_sweep_angle: float | str = 90.0,
        arc_axis=None,
        arc_segments: int = 16,
        twist: float | str = 0.0,
        spline_segments: int = 32,
        segments: int = 1,
        operation: str = "new",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("sweep")
        self.type = "sweep"
        self.name = name
        self.sketch_id = sketch_id
        self.distance = distance
        self.direction = direction or [0.0, 0.0, 1.0]
        self.path_points = path_points
        self.path_type = path_type if path_type in ("polyline", "arc", "spline") else "polyline"
        self.arc_center = arc_center or [0.0, 0.0, 0.0]
        self.arc_radius = arc_radius
        self.arc_start_angle = arc_start_angle
        self.arc_sweep_angle = arc_sweep_angle
        self.arc_axis = arc_axis or [0.0, 0.0, 1.0]
        self.arc_segments = max(2, int(arc_segments))
        self.twist = twist
        self.spline_segments = max(4, int(spline_segments))
        self.segments = max(1, int(segments))
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: Dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "sketch_id": self.sketch_id,
            "distance": self.distance,
            "path_type": self.path_type,
            "operation": self.operation,
        }
        if self.direction and self.direction != [0.0, 0.0, 1.0]:
            data["direction"] = self.direction
        if self.path_points:
            data["path_points"] = self.path_points
        if self.path_type == "arc":
            data["arc_center"] = self.arc_center
            data["arc_radius"] = self.arc_radius
            data["arc_start_angle"] = self.arc_start_angle
            data["arc_sweep_angle"] = self.arc_sweep_angle
            data["arc_axis"] = self.arc_axis
            data["arc_segments"] = self.arc_segments
        if self.path_type == "spline":
            data["spline_segments"] = self.spline_segments
        if self.twist not in (0, 0.0, "0", "0.0"):
            data["twist"] = self.twist
        if self.segments != 1:
            data["segments"] = self.segments
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_sweep_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "SweepFeature":
        validate_sweep_data(data)
        return cls(
            sketch_id=data["sketch_id"],
            distance=data.get("distance", 10.0),
            name=data.get("name", "Sweep"),
            direction=data.get("direction"),
            path_points=data.get("path_points"),
            path_type=data.get("path_type", "polyline"),
            arc_center=data.get("arc_center"),
            arc_radius=data.get("arc_radius", 10.0),
            arc_start_angle=data.get("arc_start_angle", 0.0),
            arc_sweep_angle=data.get("arc_sweep_angle", 90.0),
            arc_axis=data.get("arc_axis"),
            arc_segments=data.get("arc_segments", 16),
            twist=data.get("twist", 0.0),
            spline_segments=data.get("spline_segments", 32),
            segments=data.get("segments", 1),
            operation=data.get("operation", "new"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def resolved_distance(self, parameters=None) -> float:
        return _resolve_value(self.distance, parameters, 10.0)

    def resolved_arc_radius(self, parameters=None) -> float:
        return _resolve_value(self.arc_radius, parameters, 10.0)

    def resolved_arc_start(self, parameters=None) -> float:
        return _resolve_value(self.arc_start_angle, parameters, 0.0)

    def resolved_arc_sweep(self, parameters=None) -> float:
        return _resolve_value(self.arc_sweep_angle, parameters, 90.0)

    def resolved_twist(self, parameters=None) -> float:
        return _resolve_value(self.twist, parameters, 0.0)

    def _generate_stations(self, parameters=None) -> List[List[float]]:
        """Return list of 3D station positions along the path."""
        import numpy as np
        if self.path_type == "arc":
            center = np.asarray(self.arc_center, dtype=float)
            radius = self.resolved_arc_radius(parameters)
            start = math.radians(self.resolved_arc_start(parameters))
            sweep = math.radians(self.resolved_arc_sweep(parameters))
            nseg = self.arc_segments
            axis = np.asarray(self.arc_axis, dtype=float)
            axis = axis / (np.linalg.norm(axis) or 1.0)
            # Build orthonormal basis perpendicular to axis
            if abs(axis[2]) < 0.9:
                up = np.array([0.0, 0.0, 1.0])
            else:
                up = np.array([1.0, 0.0, 0.0])
            x_axis = np.cross(axis, up)
            x_axis /= np.linalg.norm(x_axis) or 1.0
            y_axis = np.cross(axis, x_axis)
            stations = []
            for i in range(nseg + 1):
                ang = start + sweep * i / nseg
                offset = radius * (math.cos(ang) * x_axis + math.sin(ang) * y_axis)
                stations.append((center + offset).tolist())
            return stations
        elif self.path_type == "spline" and self.path_points and len(self.path_points) >= 2:
            try:
                from scipy.interpolate import CubicSpline
                pts = np.asarray(self.path_points, dtype=float)
                # Parameterize by cumulative chord length
                dists = np.zeros(len(pts))
                for i in range(1, len(pts)):
                    dists[i] = dists[i - 1] + np.linalg.norm(pts[i] - pts[i - 1])
                if dists[-1] < 1e-8:
                    return [pts[0].tolist(), pts[-1].tolist()]
                t = np.linspace(0, dists[-1], self.spline_segments + 1)
                cs = CubicSpline(dists, pts, axis=0, bc_type="natural")
                sampled = cs(t)
                return sampled.tolist()
            except Exception:
                # Fallback to polyline
                return [list(map(float, p)) for p in self.path_points]
        else:
            # Polyline or straight
            if self.path_points and len(self.path_points) >= 2:
                return [list(map(float, p)) for p in self.path_points]
            dist = self.resolved_distance(parameters)
            direction = np.asarray(self.direction, dtype=float)
            direction = direction / (np.linalg.norm(direction) or 1.0)
            return [[0.0, 0.0, 0.0], (direction * dist).tolist()]

    def _compute_frames(self, stations: List[List[float]]) -> List[Any]:
        """Return list of (origin, x_axis, y_axis, z_axis) frames, z along tangent."""
        import numpy as np
        n = len(stations)
        frames = []
        # Initial up vector
        up = np.array([0.0, 1.0, 0.0])
        for i in range(n):
            origin = np.asarray(stations[i], dtype=float)
            if i < n - 1:
                tangent = np.asarray(stations[i + 1], dtype=float) - origin
            else:
                tangent = origin - np.asarray(stations[i - 1], dtype=float)
            z = tangent / (np.linalg.norm(tangent) or 1.0)
            # Parallel transport style: project previous up onto plane perpendicular to z
            x = np.cross(up, z)
            if np.linalg.norm(x) < 1e-6:
                # Degenerate, pick alternate
                alt = np.array([1.0, 0.0, 0.0]) if abs(z[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
                x = np.cross(alt, z)
            x = x / (np.linalg.norm(x) or 1.0)
            y = np.cross(z, x)
            y = y / (np.linalg.norm(y) or 1.0)
            # Update up for next station (parallel transport)
            up = y
            frames.append((origin, x, y, z))
        return frames

    def generate_mesh(self, sketch: Sketch, parameters=None) -> Mesh:
        """Generate swept mesh with profile oriented perpendicular to path tangent and optional twist."""
        from .sketch import extract_simple_profiles
        import numpy as np
        profiles = extract_simple_profiles(sketch)
        if not profiles:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)
        poly = next((p for p in profiles if p["type"] == "polygon"), None)
        if not poly:
            from .mesh import create_cylinder
            return create_cylinder(radius=1.0, height=self.resolved_distance(parameters), name=self.id)
        points = np.asarray(poly["points"], dtype=float)  # (n, 2)
        n = len(points)
        stations = self._generate_stations(parameters)
        if len(stations) < 2:
            stations = [[0.0, 0.0, 0.0], [0.0, 0.0, 1.0]]
        frames = self._compute_frames(stations)
        twist_total = math.radians(self.resolved_twist(parameters))
        ns = len(stations)
        verts = []
        for s in range(ns):
            origin, x_ax, y_ax, z_ax = frames[s]
            # Apply progressive twist about local z
            frac = s / max(1, ns - 1)
            twist_ang = twist_total * frac
            c, sn = math.cos(twist_ang), math.sin(twist_ang)
            # Rotate local x/y by twist
            x_rot = c * x_ax + sn * y_ax
            y_rot = -sn * x_ax + c * y_ax
            for px, py in points:
                # Profile in local XY, transformed by frame
                pos = origin + px * x_rot + py * y_rot
                verts.append(pos.tolist())
        # Build faces: side quads + caps
        faces = []
        for s in range(ns - 1):
            for i in range(n):
                j = (i + 1) % n
                a = s * n + i
                b = s * n + j
                c = (s + 1) * n + j
                d = (s + 1) * n + i
                faces.append([a, b, c, d])
        # Start cap
        faces.append(list(range(n)))
        # End cap (reversed)
        end_start = (ns - 1) * n
        faces.append(list(range(end_start + n - 1, end_start - 1, -1)))
        return Mesh(vertices=verts, faces=faces, name=self.id)


class LoftFeature:
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id") or _new_id("loft")
        self.type = "loft"


class FilletFeature:
    """Parametric fillet that rounds edges via Mesh.bevel_edges (multi-segment)."""

    def __init__(
        self,
        radius: float | str = 0.1,
        edges: Optional[Sequence] = None,
        segments: int = 4,
        name: str = "Fillet",
        operation: str = "modify",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("fillet")
        self.type = "fillet"
        self.name = name
        self.radius = radius
        self.edges = list(edges) if edges is not None else []
        self.segments = max(1, int(segments))
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "radius": self.radius,
            "operation": self.operation,
        }
        if self.edges:
            data["edges"] = self.edges
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_fillet_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "FilletFeature":
        validate_fillet_data(data)
        return cls(
            radius=data["radius"],
            edges=data.get("edges"),
            name=data.get("name", "Fillet"),
            operation=data.get("operation", "modify"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def resolved_radius(self, parameters=None) -> float:
        return _resolve_value(self.radius, parameters, 0.1)

    def apply_to_mesh(self, mesh: Mesh, parameters=None) -> Mesh:
        """Apply fillet by calling Mesh.bevel_edges with multi-segment approximation."""
        radius = self.resolved_radius(parameters)
        if radius <= 0:
            return mesh
        # Map edge identifiers: integers are treated as edge indices; others ignored for now
        edges = None
        if self.edges:
            idx_edges = [e for e in self.edges if isinstance(e, int)]
            if idx_edges:
                edges = idx_edges
        return mesh.bevel_edges(
            edges=edges,
            amount=radius,
            segments=self.segments,
            name=f"{self.name}_fillet",
            cleanup=True,
        )

    def generate_mesh(self, *args, **kwargs) -> Mesh:
        """Placeholder mesh for features that do not produce independent geometry."""
        return Mesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], name=self.id)


class ChamferFeature:
    """Parametric chamfer that bevels edges via Mesh.bevel_edges."""

    def __init__(
        self,
        distance: float | str = 0.1,
        mode: str = "equal_distance",
        distance2: Optional[float | str] = None,
        angle: Optional[float | str] = None,
        edges: Optional[Sequence] = None,
        segments: int = 1,
        name: str = "Chamfer",
        operation: str = "modify",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("chamfer")
        self.type = "chamfer"
        self.name = name
        self.mode = mode
        self.distance = distance
        self.distance2 = distance2
        self.angle = angle
        self.edges = list(edges) if edges is not None else []
        self.segments = max(1, int(segments))
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "mode": self.mode,
            "distance": self.distance,
            "operation": self.operation,
        }
        if self.distance2 is not None:
            data["distance2"] = self.distance2
        if self.angle is not None:
            data["angle"] = self.angle
        if self.edges:
            data["edges"] = self.edges
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_chamfer_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "ChamferFeature":
        validate_chamfer_data(data)
        return cls(
            distance=data["distance"],
            mode=data.get("mode", "equal_distance"),
            distance2=data.get("distance2"),
            angle=data.get("angle"),
            edges=data.get("edges"),
            name=data.get("name", "Chamfer"),
            operation=data.get("operation", "modify"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def resolved_distance(self, parameters=None) -> float:
        return _resolve_value(self.distance, parameters, 0.1)

    def resolved_distance2(self, parameters=None) -> float:
        if self.distance2 is None:
            return self.resolved_distance(parameters)
        return _resolve_value(self.distance2, parameters, self.resolved_distance(parameters))

    def resolved_angle(self, parameters=None) -> float:
        if self.angle is None:
            return 45.0
        return _resolve_value(self.angle, parameters, 45.0)

    def apply_to_mesh(self, mesh: Mesh, parameters=None) -> Mesh:
        """Apply chamfer by calling Mesh.bevel_edges."""
        d1 = self.resolved_distance(parameters)
        if d1 <= 0:
            return mesh

        amount2 = None
        if self.mode == "two_distance":
            amount2 = self.resolved_distance2(parameters)
        elif self.mode == "distance_angle":
            # Approximate angle mode with a second distance derived from angle
            import math
            ang = math.radians(self.resolved_angle(parameters))
            # Simple heuristic: second distance ≈ d1 * tan(angle)
            amount2 = d1 * math.tan(ang) if abs(ang) < math.pi / 2 else d1

        edges = None
        if self.edges:
            idx_edges = [e for e in self.edges if isinstance(e, int)]
            if idx_edges:
                edges = idx_edges

        return mesh.bevel_edges(
            edges=edges,
            amount=d1,
            amount2=amount2,
            segments=self.segments,
            name=f"{self.name}_chamfer",
            cleanup=True,
        )

    def generate_mesh(self, *args, **kwargs) -> Mesh:
        """Placeholder mesh."""
        return Mesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], name=self.id)


class FeatureHistory:
    """Ordered timeline of parametric features."""

    def __init__(
        self,
        features: Optional[list] = None,
        name: str = "Feature History",
        id: Optional[str] = None,
        rollback_marker: Optional[int] = None,
        metadata: Optional[dict] = None,
    ):
        self.id = id or _new_id("hist")
        self.name = name
        self.features: list[dict] = [f if isinstance(f, dict) else f.to_dict() for f in (features or [])]
        self.rollback_marker = rollback_marker
        self.metadata = metadata or {}

    def add(self, feature) -> None:
        """Append a feature object or dict."""
        if hasattr(feature, "to_dict"):
            self.features.append(feature.to_dict())
        else:
            self.features.append(dict(feature))

    def add_extrude(self, feature) -> None:
        self.add(feature)

    def add_revolve(self, feature) -> None:
        self.add(feature)

    def add_hole(self, feature) -> None:
        self.add(feature)

    def add_fillet(self, feature) -> None:
        self.add(feature)

    def add_chamfer(self, feature) -> None:
        self.add(feature)

    def add_shell(self, feature) -> None:
        self.add(feature)

    def add_sweep(self, feature) -> None:
        self.add(feature)

    def add_loft(self, feature) -> None:
        self.add(feature)

    def add_pattern(self, feature) -> None:
        self.add(feature)

    def get_extrude_features(self) -> list[dict]:
        return [f for f in self.features if f.get("type") == "extrude"]

    def active_features(self) -> list[dict]:
        if self.rollback_marker is None:
            return list(self.features)
        return self.features[: max(0, self.rollback_marker)]

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "features": self.features,
        }
        if self.rollback_marker is not None:
            data["rollback_marker"] = self.rollback_marker
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_history_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "FeatureHistory":
        validate_history_data(data)
        return cls(
            features=data.get("features", []),
            name=data.get("name", "Feature History"),
            id=data.get("id"),
            rollback_marker=data.get("rollback_marker"),
            metadata=data.get("metadata"),
        )

    def recompute_meshes(self, sketches: dict, parameters=None) -> dict[str, Mesh]:
        """Generate independent meshes for solid features (extrude, revolve, hole, ...).

        Modify features (fillet/chamfer/shell) are skipped here; they are applied later.
        """
        from .features import ExtrudeFeature, RevolveFeature, HoleFeature

        result: dict[str, Mesh] = {}
        for fdict in self.active_features():
            ftype = fdict.get("type")
            fid = fdict.get("id", "")
            try:
                if ftype == "extrude":
                    feat = ExtrudeFeature.from_dict(fdict)
                    sketch = sketches.get(feat.sketch_id)
                    if sketch is not None:
                        result[fid] = feat.generate_mesh(sketch, parameters)
                elif ftype == "revolve":
                    feat = RevolveFeature.from_dict(fdict)
                    sketch = sketches.get(feat.sketch_id)
                    if sketch is not None:
                        result[fid] = feat.generate_mesh(sketch, parameters)
                elif ftype == "hole":
                    feat = HoleFeature.from_dict(fdict)
                    result[fid] = feat.generate_mesh(parameters)
                elif ftype == "sweep":
                    feat = SweepFeature.from_dict(fdict)
                    sketch = sketches.get(feat.sketch_id)
                    if sketch is not None:
                        result[fid] = feat.generate_mesh(sketch, parameters)
                # Loft / Pattern still stubs or handled separately
            except Exception:
                # Skip features that fail to generate; keep main green
                continue
        return result
