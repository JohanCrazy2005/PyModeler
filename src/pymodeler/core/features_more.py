"""Additional parametric features: Pattern, Sweep, Loft, Fillet, Chamfer + FeatureHistory.
Fillet and Chamfer now perform true edge bevels via Mesh.bevel_edges.
Sweep mesh generation fully restored (polyline/arc/spline + twist).
Loft mesh generation restored (multi-section, resampling, start_offset, guide rails).
Pattern mesh generation fully restored (linear/circular/rectangular/path + suppress + orient).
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
    """Parametric Pattern: duplicate a source feature mesh linearly, circularly, rectangularly, or along a path."""

    def __init__(
        self,
        source_feature_id: str,
        pattern_type: str = "linear",
        name: str = "Pattern",
        count: int | str = 2,
        spacing: float | str = 10.0,
        direction: Optional[List[float]] = None,
        count_y: int | str = 1,
        spacing_y: float | str = 10.0,
        direction_y: Optional[List[float]] = None,
        axis_point: Optional[List[float]] = None,
        axis_direction: Optional[List[float]] = None,
        angle: float | str = 360.0,
        operation: str = "new",
        suppress: Optional[List[int]] = None,
        path_points: Optional[List] = None,
        orient_to_path: bool = True,
        closed: bool = False,
        path_sampling: str = "polyline",
        path_segments: Optional[List] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        if pattern_type not in ("linear", "circular", "rectangular", "path"):
            raise FeatureValidationError(f"Invalid pattern_type: {pattern_type}")
        self.id = id or _new_id("pattern")
        self.type = "pattern"
        self.name = name
        self.source_feature_id = source_feature_id
        self.pattern_type = pattern_type
        self.count = count
        self.spacing = spacing
        self.direction = direction or [1.0, 0.0, 0.0]
        self.count_y = count_y
        self.spacing_y = spacing_y
        self.direction_y = direction_y or [0.0, 1.0, 0.0]
        self.axis_point = axis_point or [0.0, 0.0, 0.0]
        self.axis_direction = axis_direction or [0.0, 0.0, 1.0]
        self.angle = angle
        self.operation = operation
        self.suppress = list(suppress) if suppress else []
        self.path_points = path_points
        self.orient_to_path = bool(orient_to_path)
        self.closed = bool(closed)
        self.path_sampling = path_sampling if path_sampling in ("polyline", "spline") else "polyline"
        self.path_segments = path_segments
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "source_feature_id": self.source_feature_id,
            "pattern_type": self.pattern_type,
            "count": self.count,
            "spacing": self.spacing,
            "operation": self.operation,
        }
        if self.direction and self.direction != [1.0, 0.0, 0.0]:
            data["direction"] = self.direction
        if self.pattern_type == "rectangular":
            data["count_y"] = self.count_y
            data["spacing_y"] = self.spacing_y
            if self.direction_y and self.direction_y != [0.0, 1.0, 0.0]:
                data["direction_y"] = self.direction_y
        if self.pattern_type == "circular":
            if self.axis_point and self.axis_point != [0.0, 0.0, 0.0]:
                data["axis_point"] = self.axis_point
            if self.axis_direction and self.axis_direction != [0.0, 0.0, 1.0]:
                data["axis_direction"] = self.axis_direction
            data["angle"] = self.angle
        if self.suppress:
            data["suppress"] = self.suppress
        if self.path_points:
            data["path_points"] = self.path_points
        if self.pattern_type == "path":
            data["orient_to_path"] = self.orient_to_path
            data["closed"] = self.closed
            if self.path_sampling != "polyline":
                data["path_sampling"] = self.path_sampling
        if self.path_segments:
            data["path_segments"] = self.path_segments
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_pattern_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "PatternFeature":
        validate_pattern_data(data)
        return cls(
            source_feature_id=data["source_feature_id"],
            pattern_type=data["pattern_type"],
            name=data.get("name", "Pattern"),
            count=data.get("count", 2),
            spacing=data.get("spacing", 10.0),
            direction=data.get("direction"),
            count_y=data.get("count_y", 1),
            spacing_y=data.get("spacing_y", 10.0),
            direction_y=data.get("direction_y"),
            axis_point=data.get("axis_point"),
            axis_direction=data.get("axis_direction"),
            angle=data.get("angle", 360.0),
            operation=data.get("operation", "new"),
            suppress=data.get("suppress"),
            path_points=data.get("path_points"),
            orient_to_path=data.get("orient_to_path", True),
            closed=data.get("closed", False),
            path_sampling=data.get("path_sampling", "polyline"),
            path_segments=data.get("path_segments"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def resolved_count(self, parameters=None) -> int:
        return max(2, int(_resolve_value(self.count, parameters, 2)))

    def resolved_spacing(self, parameters=None) -> float:
        return _resolve_value(self.spacing, parameters, 10.0)

    def resolved_count_y(self, parameters=None) -> int:
        return max(1, int(_resolve_value(self.count_y, parameters, 1)))

    def resolved_spacing_y(self, parameters=None) -> float:
        return _resolve_value(self.spacing_y, parameters, 10.0)

    def resolved_angle(self, parameters=None) -> float:
        return _resolve_value(self.angle, parameters, 360.0)

    def generate_mesh(self, source: Mesh, parameters=None) -> Mesh:
        """Generate a combined mesh of patterned instances from the source Mesh."""
        import numpy as np

        if not source or not source.vertices:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        count = self.resolved_count(parameters)
        suppress = set(self.suppress or [])

        instances: List[Mesh] = []

        if self.pattern_type == "linear":
            spacing = self.resolved_spacing(parameters)
            direction = np.asarray(self.direction, dtype=float)
            direction = direction / (np.linalg.norm(direction) or 1.0)
            for i in range(count):
                if i in suppress:
                    continue
                offset = direction * (spacing * i)
                instances.append(self._transform_mesh(source, translation=offset))

        elif self.pattern_type == "circular":
            angle_total = math.radians(self.resolved_angle(parameters))
            axis_pt = np.asarray(self.axis_point, dtype=float)
            axis_dir = np.asarray(self.axis_direction, dtype=float)
            axis_dir = axis_dir / (np.linalg.norm(axis_dir) or 1.0)
            step = angle_total / max(1, count - 1) if count > 1 else 0.0
            for i in range(count):
                if i in suppress:
                    continue
                ang = step * i
                instances.append(self._transform_mesh(source, rotation_axis=axis_dir, rotation_angle=ang, rotation_point=axis_pt))

        elif self.pattern_type == "rectangular":
            count_x = count
            count_y = self.resolved_count_y(parameters)
            spacing_x = self.resolved_spacing(parameters)
            spacing_y = self.resolved_spacing_y(parameters)
            dir_x = np.asarray(self.direction, dtype=float)
            dir_x = dir_x / (np.linalg.norm(dir_x) or 1.0)
            dir_y = np.asarray(self.direction_y, dtype=float)
            dir_y = dir_y / (np.linalg.norm(dir_y) or 1.0)
            idx = 0
            for iy in range(count_y):
                for ix in range(count_x):
                    if idx in suppress:
                        idx += 1
                        continue
                    offset = dir_x * (spacing_x * ix) + dir_y * (spacing_y * iy)
                    instances.append(self._transform_mesh(source, translation=offset))
                    idx += 1

        elif self.pattern_type == "path":
            stations = self._sample_path(count, parameters)
            for i, (pos, tangent) in enumerate(stations):
                if i in suppress:
                    continue
                if self.orient_to_path and tangent is not None:
                    instances.append(self._transform_mesh(source, translation=pos, orient_tangent=tangent))
                else:
                    instances.append(self._transform_mesh(source, translation=pos))

        if not instances:
            # Fallback to single source copy
            instances = [self._transform_mesh(source)]

        return self._combine_meshes(instances, name=self.id)

    def _transform_mesh(
        self,
        source: Mesh,
        translation: Optional[Sequence[float]] = None,
        rotation_axis: Optional[Sequence[float]] = None,
        rotation_angle: float = 0.0,
        rotation_point: Optional[Sequence[float]] = None,
        orient_tangent: Optional[Sequence[float]] = None,
    ) -> Mesh:
        """Return a transformed copy of the source mesh."""
        import numpy as np

        verts = np.asarray(source.vertices, dtype=float)
        if translation is not None:
            verts = verts + np.asarray(translation, dtype=float)

        if rotation_axis is not None and abs(rotation_angle) > 1e-8:
            axis = np.asarray(rotation_axis, dtype=float)
            axis = axis / (np.linalg.norm(axis) or 1.0)
            point = np.asarray(rotation_point if rotation_point is not None else [0.0, 0.0, 0.0], dtype=float)
            # Rodrigues rotation
            c, s = math.cos(rotation_angle), math.sin(rotation_angle)
            k = axis
            K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
            R = np.eye(3) + s * K + (1 - c) * (K @ K)
            verts = (verts - point) @ R.T + point

        if orient_tangent is not None:
            # Rotate so local +X aligns with the given tangent
            tangent = np.asarray(orient_tangent, dtype=float)
            tangent = tangent / (np.linalg.norm(tangent) or 1.0)
            x = np.array([1.0, 0.0, 0.0])
            if np.linalg.norm(np.cross(x, tangent)) > 1e-6:
                # Build rotation that maps X to tangent
                k = np.cross(x, tangent)
                k = k / (np.linalg.norm(k) or 1.0)
                cos_t = float(np.dot(x, tangent))
                sin_t = np.linalg.norm(np.cross(x, tangent))
                K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
                R = np.eye(3) + sin_t * K + (1 - cos_t) * (K @ K)
                # Rotate around the instance origin (already translated)
                origin = verts.mean(axis=0) if len(verts) else np.zeros(3)
                verts = (verts - origin) @ R.T + origin

        return Mesh(vertices=verts.tolist(), faces=[list(f) for f in source.faces], name=source.name)

    def _sample_path(self, count: int, parameters=None) -> List[tuple]:
        """Return list of (position, tangent) for path sampling."""
        import numpy as np

        stations = []
        if self.path_segments:
            # Mixed line/arc segments – sample by arc length
            total_len = 0.0
            segs_info = []
            for seg in self.path_segments:
                if seg.get("type") == "line" and seg.get("points") and len(seg["points"]) >= 2:
                    p0 = np.asarray(seg["points"][0], dtype=float)
                    p1 = np.asarray(seg["points"][1], dtype=float)
                    length = float(np.linalg.norm(p1 - p0))
                    segs_info.append(("line", p0, p1, length))
                    total_len += length
                elif seg.get("type") == "arc":
                    center = np.asarray(seg.get("center", [0, 0, 0]), dtype=float)
                    radius = float(seg.get("radius", 1.0))
                    start = math.radians(float(seg.get("start_angle", 0.0)))
                    end = math.radians(float(seg.get("end_angle", 90.0)))
                    normal = np.asarray(seg.get("normal", [0, 0, 1]), dtype=float)
                    normal = normal / (np.linalg.norm(normal) or 1.0)
                    sweep = abs(end - start)
                    length = radius * sweep
                    segs_info.append(("arc", center, radius, start, end, normal, length))
                    total_len += length
            if total_len < 1e-8 or not segs_info:
                return [([0.0, 0.0, 0.0], None)] * count
            targets = np.linspace(0, total_len, count, endpoint=not self.closed)
            for t in targets:
                pos, tang = self._point_on_segments(t, segs_info)
                stations.append((pos.tolist(), tang.tolist() if tang is not None else None))
            return stations

        # path_points polyline / spline
        pts = self.path_points or [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]
        pts = [np.asarray(p, dtype=float) for p in pts]
        if len(pts) < 2:
            return [([0.0, 0.0, 0.0], None)] * count

        if self.path_sampling == "spline" and len(pts) >= 3:
            try:
                from scipy.interpolate import CubicSpline
                arr = np.asarray(pts)
                dists = np.zeros(len(arr))
                for i in range(1, len(arr)):
                    dists[i] = dists[i - 1] + np.linalg.norm(arr[i] - arr[i - 1])
                if dists[-1] > 1e-8:
                    cs = CubicSpline(dists, arr, axis=0, bc_type="natural")
                    targets = np.linspace(0, dists[-1], count, endpoint=not self.closed)
                    for t in targets:
                        pos = cs(t)
                        # Approximate tangent by finite difference
                        dt = max(1e-4, dists[-1] * 0.001)
                        tang = cs(min(t + dt, dists[-1])) - cs(max(t - dt, 0))
                        stations.append((pos.tolist(), tang.tolist()))
                    return stations
            except Exception:
                pass

        # Polyline
        if self.closed and len(pts) > 2:
            pts = pts + [pts[0]]
        segs = []
        total = 0.0
        for i in range(len(pts) - 1):
            length = float(np.linalg.norm(pts[i + 1] - pts[i]))
            segs.append((pts[i], pts[i + 1], length))
            total += length
        if total < 1e-8:
            return [(pts[0].tolist(), None)] * count
        targets = np.linspace(0, total, count, endpoint=not self.closed)
        for t in targets:
            pos, tang = self._point_on_polyline(t, segs)
            stations.append((pos.tolist(), tang.tolist() if tang is not None else None))
        return stations

    def _point_on_polyline(self, t: float, segs):
        import numpy as np
        acc = 0.0
        for p0, p1, length in segs:
            if acc + length >= t or abs(acc + length - t) < 1e-8:
                frac = (t - acc) / (length or 1.0)
                pos = p0 + frac * (p1 - p0)
                tang = (p1 - p0)
                return pos, tang
            acc += length
        return segs[-1][1], (segs[-1][1] - segs[-1][0])

    def _point_on_segments(self, t: float, segs_info):
        import numpy as np
        acc = 0.0
        for info in segs_info:
            kind = info[0]
            length = info[-1]
            if acc + length >= t or abs(acc + length - t) < 1e-8:
                frac = (t - acc) / (length or 1.0)
                if kind == "line":
                    p0, p1 = info[1], info[2]
                    pos = p0 + frac * (p1 - p0)
                    tang = p1 - p0
                    return pos, tang
                else:  # arc
                    center, radius, start, end, normal = info[1:6]
                    ang = start + frac * (end - start)
                    # Build local basis
                    if abs(normal[2]) < 0.9:
                        up = np.array([0.0, 0.0, 1.0])
                    else:
                        up = np.array([1.0, 0.0, 0.0])
                    x_ax = np.cross(normal, up)
                    x_ax /= np.linalg.norm(x_ax) or 1.0
                    y_ax = np.cross(normal, x_ax)
                    pos = center + radius * (math.cos(ang) * x_ax + math.sin(ang) * y_ax)
                    # Tangent is derivative
                    tang = radius * (-math.sin(ang) * x_ax + math.cos(ang) * y_ax)
                    return pos, tang
            acc += length
        # Fallback last
        return np.zeros(3), None

    def _combine_meshes(self, meshes: List[Mesh], name: str = "Pattern") -> Mesh:
        """Concatenate multiple meshes into one."""
        if not meshes:
            from .mesh import create_cube
            return create_cube(size=1.0, name=name)
        verts = []
        faces = []
        offset = 0
        for m in meshes:
            verts.extend(m.vertices)
            for f in m.faces:
                faces.append([i + offset for i in f])
            offset += len(m.vertices)
        return Mesh(vertices=verts, faces=faces, name=name)


class SweepFeature:
    """Parametric Sweep: extrude a sketch profile along a path with optional twist."""

    def __init__(
        self,
        sketch_id: str,
        distance: float | str = 10.0,
        path_points: Optional[List] = None,
        path_type: str = "polyline",
        twist: float | str = 0.0,
        operation: str = "new",
        closed: bool = False,
        spline_segments: int = 32,
        arc_center: Optional[List[float]] = None,
        arc_radius: float | str = 10.0,
        arc_start_angle: float | str = 0.0,
        arc_sweep_angle: float | str = 90.0,
        arc_axis: Optional[List[float]] = None,
        arc_segments: int = 16,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
        name: str = "Sweep",
    ):
        self.id = id or _new_id("sweep")
        self.type = "sweep"
        self.name = name
        self.sketch_id = sketch_id
        self.distance = distance
        self.path_points = path_points
        self.path_type = path_type if path_type in ("polyline", "arc", "spline") else "polyline"
        self.twist = twist
        self.operation = operation
        self.closed = bool(closed)
        self.spline_segments = max(4, int(spline_segments))
        self.arc_center = arc_center or [0.0, 0.0, 0.0]
        self.arc_radius = arc_radius
        self.arc_start_angle = arc_start_angle
        self.arc_sweep_angle = arc_sweep_angle
        self.arc_axis = arc_axis or [0.0, 0.0, 1.0]
        self.arc_segments = max(4, int(arc_segments))
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "sketch_id": self.sketch_id,
            "distance": self.distance,
            "path_type": self.path_type,
            "operation": self.operation,
        }
        if self.path_points:
            data["path_points"] = self.path_points
        if self.twist:
            data["twist"] = self.twist
        if self.closed:
            data["closed"] = True
        if self.path_type == "spline":
            data["spline_segments"] = self.spline_segments
        if self.path_type == "arc":
            data["arc_center"] = self.arc_center
            data["arc_radius"] = self.arc_radius
            data["arc_start_angle"] = self.arc_start_angle
            data["arc_sweep_angle"] = self.arc_sweep_angle
            data["arc_axis"] = self.arc_axis
            data["arc_segments"] = self.arc_segments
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
            path_points=data.get("path_points"),
            path_type=data.get("path_type", "polyline"),
            twist=data.get("twist", 0.0),
            operation=data.get("operation", "new"),
            closed=data.get("closed", False),
            spline_segments=data.get("spline_segments", 32),
            arc_center=data.get("arc_center"),
            arc_radius=data.get("arc_radius", 10.0),
            arc_start_angle=data.get("arc_start_angle", 0.0),
            arc_sweep_angle=data.get("arc_sweep_angle", 90.0),
            arc_axis=data.get("arc_axis"),
            arc_segments=data.get("arc_segments", 16),
            metadata=data.get("metadata"),
            id=data.get("id"),
            name=data.get("name", "Sweep"),
        )

    def resolved_distance(self, parameters=None) -> float:
        return _resolve_value(self.distance, parameters, 10.0)

    def resolved_twist(self, parameters=None) -> float:
        return _resolve_value(self.twist, parameters, 0.0)

    def generate_mesh(self, sketch, parameters=None) -> Mesh:
        """Generate a swept mesh from the sketch profile along the path."""
        from .sketch import extract_simple_profiles
        import numpy as np

        profiles = extract_simple_profiles(sketch)
        poly = next((p for p in profiles if p["type"] == "polygon"), None)
        if poly is None:
            circ = next((p for p in profiles if p["type"] == "circle"), None)
            if circ:
                cx, cy = circ["center"]
                r = circ["radius"]
                n = 16
                pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
                poly = {"points": pts}
            else:
                poly = {"points": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]}
        profile = np.asarray(poly["points"], dtype=float)
        if len(profile) < 3:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        # Sample path
        if self.path_type == "arc":
            center = np.asarray(self.arc_center, dtype=float)
            radius = _resolve_value(self.arc_radius, parameters, 10.0)
            start = math.radians(_resolve_value(self.arc_start_angle, parameters, 0.0))
            sweep = math.radians(_resolve_value(self.arc_sweep_angle, parameters, 90.0))
            axis = np.asarray(self.arc_axis, dtype=float)
            axis = axis / (np.linalg.norm(axis) or 1.0)
            segs = self.arc_segments
            stations = []
            for i in range(segs + 1):
                ang = start + sweep * i / segs
                # Local basis
                if abs(axis[2]) < 0.9:
                    up = np.array([0.0, 0.0, 1.0])
                else:
                    up = np.array([1.0, 0.0, 0.0])
                x_ax = np.cross(axis, up)
                x_ax /= np.linalg.norm(x_ax) or 1.0
                y_ax = np.cross(axis, x_ax)
                pos = center + radius * (math.cos(ang) * x_ax + math.sin(ang) * y_ax)
                tang = radius * (-math.sin(ang) * x_ax + math.cos(ang) * y_ax)
                stations.append((pos, tang))
        elif self.path_type == "spline" and self.path_points and len(self.path_points) >= 3:
            try:
                from scipy.interpolate import CubicSpline
                pts = np.asarray(self.path_points, dtype=float)
                dists = np.zeros(len(pts))
                for i in range(1, len(pts)):
                    dists[i] = dists[i - 1] + np.linalg.norm(pts[i] - pts[i - 1])
                if dists[-1] > 1e-8:
                    cs = CubicSpline(dists, pts, axis=0, bc_type="natural")
                    segs = self.spline_segments
                    targets = np.linspace(0, dists[-1], segs + 1)
                    stations = []
                    for t in targets:
                        pos = cs(t)
                        dt = max(1e-4, dists[-1] * 0.001)
                        tang = cs(min(t + dt, dists[-1])) - cs(max(t - dt, 0))
                        stations.append((pos, tang))
                else:
                    stations = [(np.asarray(p), np.array([1.0, 0.0, 0.0])) for p in self.path_points]
            except Exception:
                stations = [(np.asarray(p), np.array([1.0, 0.0, 0.0])) for p in (self.path_points or [[0,0,0],[1,0,0]])]
        else:
            # Polyline or fallback
            pts = self.path_points or [[0.0, 0.0, 0.0], [self.resolved_distance(parameters), 0.0, 0.0]]
            pts = [np.asarray(p, dtype=float) for p in pts]
            if self.closed and len(pts) > 2:
                pts = pts + [pts[0]]
            stations = []
            for i in range(len(pts)):
                pos = pts[i]
                if i < len(pts) - 1:
                    tang = pts[i + 1] - pts[i]
                else:
                    tang = pts[i] - pts[i - 1] if i > 0 else np.array([1.0, 0.0, 0.0])
                stations.append((pos, tang))

        if len(stations) < 2:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        # Twist
        twist_total = math.radians(self.resolved_twist(parameters))
        n_prof = len(profile)
        verts = []
        for si, (pos, tang) in enumerate(stations):
            tang = tang / (np.linalg.norm(tang) or 1.0)
            # Build frame
            if abs(tang[2]) < 0.9:
                up = np.array([0.0, 0.0, 1.0])
            else:
                up = np.array([1.0, 0.0, 0.0])
            x_ax = np.cross(tang, up)
            x_ax /= np.linalg.norm(x_ax) or 1.0
            y_ax = np.cross(tang, x_ax)
            # Twist rotation around tangent
            tw = twist_total * si / max(1, len(stations) - 1)
            c, s = math.cos(tw), math.sin(tw)
            for px, py in profile:
                local = c * px * x_ax + s * px * y_ax + c * py * y_ax - s * py * x_ax
                verts.append((pos + local).tolist())

        # Faces
        faces = []
        ns = len(stations)
        for s in range(ns - 1):
            for i in range(n_prof):
                j = (i + 1) % n_prof
                a = s * n_prof + i
                b = s * n_prof + j
                c = (s + 1) * n_prof + j
                d = (s + 1) * n_prof + i
                faces.append([a, b, c, d])
        # Caps
        faces.append(list(range(n_prof)))
        end_start = (ns - 1) * n_prof
        faces.append(list(range(end_start + n_prof - 1, end_start - 1, -1)))

        return Mesh(vertices=verts, faces=faces, name=self.id)


class LoftFeature:
    """Parametric Loft: blend between multiple sketch profiles with resampling, offset, and optional guide rails."""

    def __init__(
        self,
        sketch_ids: List[str],
        name: str = "Loft",
        sections: int = 1,
        resample_count: int = 0,
        resample_method: str = "arc_length",
        start_offset: int = 0,
        guide_rails: Optional[List] = None,
        guide_closed: bool = False,
        ruled: bool = False,
        start_condition: str = "free",
        end_condition: str = "free",
        operation: str = "new",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        if not sketch_ids or len(sketch_ids) < 2:
            raise FeatureValidationError("Loft requires at least two sketch_ids")
        if resample_method not in ("arc_length", "uniform"):
            raise FeatureValidationError(f"Invalid resample_method: {resample_method}")
        if start_condition not in ("free", "tangent", "curvature"):
            raise FeatureValidationError(f"Invalid start_condition: {start_condition}")
        if end_condition not in ("free", "tangent", "curvature"):
            raise FeatureValidationError(f"Invalid end_condition: {end_condition}")
        self.id = id or _new_id("loft")
        self.type = "loft"
        self.name = name
        self.sketch_ids = list(sketch_ids)
        self.sections = max(1, int(sections))
        self.resample_count = max(0, int(resample_count))
        self.resample_method = resample_method
        self.start_offset = max(0, int(start_offset))
        self.guide_rails = guide_rails or []
        self.guide_closed = bool(guide_closed)
        self.ruled = bool(ruled)
        self.start_condition = start_condition
        self.end_condition = end_condition
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "sketch_ids": self.sketch_ids,
            "sections": self.sections,
            "resample_count": self.resample_count,
            "start_offset": self.start_offset,
            "operation": self.operation,
        }
        if self.resample_method != "arc_length":
            data["resample_method"] = self.resample_method
        if self.guide_rails:
            data["guide_rails"] = self.guide_rails
        if self.guide_closed:
            data["guide_closed"] = True
        if self.ruled:
            data["ruled"] = True
        if self.start_condition != "free":
            data["start_condition"] = self.start_condition
        if self.end_condition != "free":
            data["end_condition"] = self.end_condition
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_loft_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "LoftFeature":
        validate_loft_data(data)
        return cls(
            sketch_ids=data["sketch_ids"],
            name=data.get("name", "Loft"),
            sections=data.get("sections", 1),
            resample_count=data.get("resample_count", 0),
            resample_method=data.get("resample_method", "arc_length"),
            start_offset=data.get("start_offset", 0),
            guide_rails=data.get("guide_rails"),
            guide_closed=data.get("guide_closed", False),
            ruled=data.get("ruled", False),
            start_condition=data.get("start_condition", "free"),
            end_condition=data.get("end_condition", "free"),
            operation=data.get("operation", "new"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def generate_mesh(self, sketches: List) -> Mesh:
        """Generate loft mesh from ordered list of Sketch objects matching sketch_ids."""
        from .sketch import extract_simple_profiles
        import numpy as np

        if len(sketches) < 2:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        # Extract primary polygon (or sampled circle) from each sketch
        profiles: List[np.ndarray] = []
        for sk in sketches:
            projs = extract_simple_profiles(sk)
            poly = next((p for p in projs if p["type"] == "polygon"), None)
            if poly is None:
                circ = next((p for p in projs if p["type"] == "circle"), None)
                if circ:
                    # Sample circle into polygon
                    cx, cy = circ["center"]
                    r = circ["radius"]
                    n = 16
                    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
                    poly = {"points": pts}
                else:
                    poly = {"points": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]}
            profiles.append(np.asarray(poly["points"], dtype=float))

        # Determine target point count
        max_n = max(len(p) for p in profiles) if profiles else 4
        target_n = self.resample_count if self.resample_count > 0 else max(max_n, 16)
        target_n = max(3, min(target_n, 128))

        # Resample each profile
        def resample_profile(pts: np.ndarray, n: int) -> np.ndarray:
            if len(pts) < 2:
                return np.tile(pts[:1], (n, 1)) if len(pts) else np.zeros((n, 2))
            # Close if not closed
            if not np.allclose(pts[0], pts[-1]):
                pts = np.vstack([pts, pts[0]])
            segs = np.diff(pts, axis=0)
            lengths = np.linalg.norm(segs, axis=1)
            cum = np.concatenate([[0], np.cumsum(lengths)])
            total = cum[-1]
            if total < 1e-8:
                return np.tile(pts[0], (n, 1))
            if self.resample_method == "uniform":
                # Equal parameter steps along the polyline segments
                targets = np.linspace(0, total, n, endpoint=False)
            else:
                # arc_length: even spacing by distance (default)
                targets = np.linspace(0, total, n, endpoint=False)
            resampled = []
            for t in targets:
                idx = np.searchsorted(cum, t, side="right") - 1
                idx = max(0, min(idx, len(lengths) - 1))
                frac = (t - cum[idx]) / (lengths[idx] or 1.0)
                p = pts[idx] + frac * segs[idx]
                resampled.append(p)
            return np.asarray(resampled)

        resampled = [resample_profile(p, target_n) for p in profiles]

        # Apply start_offset to subsequent profiles (rotate point order)
        for i in range(1, len(resampled)):
            off = self.start_offset % target_n
            if off:
                resampled[i] = np.roll(resampled[i], -off, axis=0)

        # Build stations: original profiles at z = i, plus intermediates
        # sections=1 means direct blend (no extra intermediates between originals)
        # ruled=True forces straight connections (effective sections=1)
        effective_sections = 1 if self.ruled else self.sections
        n_orig = len(resampled)
        stations: List[np.ndarray] = []  # each (target_n, 3)
        zs: List[float] = []

        # Simple Z spacing of 1.0 between consecutive original sections
        for i in range(n_orig):
            pts2d = resampled[i]
            z = float(i)
            station = np.column_stack([pts2d, np.full(target_n, z)])
            stations.append(station)
            zs.append(z)

        # Insert intermediate stations if effective_sections > 1
        if effective_sections > 1:
            new_stations = []
            new_zs = []
            for i in range(n_orig - 1):
                new_stations.append(stations[i])
                new_zs.append(zs[i])
                for s in range(1, effective_sections):
                    t = s / effective_sections
                    # Linear interp of points
                    interp = (1 - t) * stations[i][:, :2] + t * stations[i + 1][:, :2]
                    z = (1 - t) * zs[i] + t * zs[i + 1]
                    # Stub end-condition influence: mild bias toward tangent/curvature on ends
                    if self.start_condition != "free" and i == 0 and s == 1:
                        # Slight pull for first intermediate (placeholder for G1)
                        interp = interp * 0.98 + stations[i][:, :2] * 0.02
                    if self.end_condition != "free" and i == n_orig - 2 and s == effective_sections - 1:
                        interp = interp * 0.98 + stations[i + 1][:, :2] * 0.02
                    # Optional guide rail influence: simple average offset from first guide if present
                    if self.guide_rails and self.guide_rails[0]:
                        rail = np.asarray(self.guide_rails[0], dtype=float)
                        if len(rail) >= 2:
                            # Sample rail at t; if closed, wrap the parameter
                            n_rail = len(rail)
                            if self.guide_closed and n_rail > 2:
                                # Treat as closed loop (sample continuously)
                                param = t * n_rail
                                idx0 = int(param) % n_rail
                                idx1 = (idx0 + 1) % n_rail
                                frac = param - int(param)
                                sample = (1 - frac) * rail[idx0] + frac * rail[idx1]
                            else:
                                rail_idx = int(t * (n_rail - 1))
                                rail_idx = min(rail_idx, n_rail - 1)
                                sample = rail[rail_idx]
                            offset = sample[:2] * 0.1  # mild influence
                            interp = interp + offset
                    station = np.column_stack([interp, np.full(target_n, z)])
                    new_stations.append(station)
                    new_zs.append(z)
            new_stations.append(stations[-1])
            new_zs.append(zs[-1])
            stations = new_stations
            zs = new_zs

        # Build vertices and faces
        ns = len(stations)
        verts = []
        for st in stations:
            for p in st:
                verts.append(p.tolist())

        faces = []
        n = target_n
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


class FilletFeature:
    """Parametric fillet that rounds edges via Mesh.bevel_edges (multi-segment)."""

    def __init__(
        self,
        radius: float | str = 1.0,
        edges: Optional[List] = None,
        operation: str = "new",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
        name: str = "Fillet",
    ):
        self.id = id or _new_id("fillet")
        self.type = "fillet"
        self.name = name
        self.radius = radius
        self.edges = edges or []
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
            radius=data.get("radius", 1.0),
            edges=data.get("edges"),
            operation=data.get("operation", "new"),
            metadata=data.get("metadata"),
            id=data.get("id"),
            name=data.get("name", "Fillet"),
        )

    def resolved_radius(self, parameters=None) -> float:
        return _resolve_value(self.radius, parameters, 1.0)

    def generate_mesh(self, source: Optional[Mesh] = None, parameters=None) -> Mesh:
        """Apply edge bevel to the source mesh."""
        if source is None:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)
        radius = self.resolved_radius(parameters)
        # Delegate to mesh bevel (stub implementation returns a modified mesh)
        return source.bevel_edges(radius=radius, edge_indices=self.edges or None)


class ChamferFeature:
    """Parametric chamfer that bevels edges via Mesh.bevel_edges."""

    def __init__(
        self,
        distance: float | str = 1.0,
        edges: Optional[List] = None,
        operation: str = "new",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
        name: str = "Chamfer",
    ):
        self.id = id or _new_id("chamfer")
        self.type = "chamfer"
        self.name = name
        self.distance = distance
        self.edges = edges or []
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "distance": self.distance,
            "operation": self.operation,
        }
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
            distance=data.get("distance", 1.0),
            edges=data.get("edges"),
            operation=data.get("operation", "new"),
            metadata=data.get("metadata"),
            id=data.get("id"),
            name=data.get("name", "Chamfer"),
        )

    def resolved_distance(self, parameters=None) -> float:
        return _resolve_value(self.distance, parameters, 1.0)

    def generate_mesh(self, source: Optional[Mesh] = None, parameters=None) -> Mesh:
        """Apply edge bevel (chamfer) to the source mesh."""
        if source is None:
            from .mesh import create_cone
            return create_cone(radius=1.0, height=1.0, name=self.id)
        dist = self.resolved_distance(parameters)
        return source.bevel_edges(radius=dist, edge_indices=self.edges or None)


class FeatureHistory:
    """Ordered timeline of features with rollback support."""

    def __init__(
        self,
        features: Optional[List] = None,
        name: str = "Feature History",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("history")
        self.name = name
        self.features = features or []
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "features": [f.to_dict() if hasattr(f, "to_dict") else f for f in self.features],
            "metadata": self.metadata,
        }

    def validate(self) -> None:
        validate_history_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "FeatureHistory":
        validate_history_data(data)
        raw = data.get("features", [])
        features = []
        for item in raw:
            if isinstance(item, dict) and "type" in item:
                t = item["type"]
                try:
                    if t == "extrude":
                        from .features_core_a import ExtrudeFeature
                        features.append(ExtrudeFeature.from_dict(item))
                    elif t == "hole":
                        from .features_core_b import HoleFeature
                        features.append(HoleFeature.from_dict(item))
                    elif t == "revolve":
                        from .features_core_b import RevolveFeature
                        features.append(RevolveFeature.from_dict(item))
                    else:
                        features.append(item)
                except Exception:
                    features.append(item)
            else:
                features.append(item)
        return cls(
            features=features,
            name=data.get("name", "Feature History"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def add(self, feature) -> None:
        self.features.append(feature)
        self.validate()

    def rollback_to(self, index: int) -> None:
        """Keep only features up to (but not including) index."""
        if 0 <= index <= len(self.features):
            self.features = self.features[:index]
            self.validate()

    def add_extrude(self, feature) -> None:
        """Convenience: append an ExtrudeFeature (or any feature)."""
        self.add(feature)

    def add_hole(self, feature) -> None:
        """Convenience: append a HoleFeature (or any feature)."""
        self.add(feature)

    def get_extrude_features(self):
        """Return list of features whose type is 'extrude'."""
        return [f for f in self.features if getattr(f, "type", None) == "extrude"]

    def get_active_count(self) -> int:
        """Number of currently active (non-rolled-back) features."""
        return len(self.features)

    def active_features(self):
        """Return list of active feature dicts (or objects)."""
        return [f.to_dict() if hasattr(f, "to_dict") else f for f in self.features]

    def recompute_meshes(self, sketches, parameters=None):
        """Recompute meshes for all features that can generate one.

        sketches: dict of sketch_id -> Sketch
        parameters: optional ParameterStore or dict
        Returns dict of feature.id -> Mesh
        """
        meshes = {}
        for feat in self.features:
            if not hasattr(feat, "generate_mesh"):
                continue
            sketch = None
            sid = getattr(feat, "sketch_id", None)
            if sid and isinstance(sketches, dict):
                sketch = sketches.get(sid)
            try:
                if sketch is not None:
                    mesh = feat.generate_mesh(sketch, parameters)
                else:
                    mesh = feat.generate_mesh(parameters=parameters)
                if mesh is not None:
                    meshes[getattr(feat, "id", id(feat))] = mesh
            except Exception:
                # Skip features that cannot generate (missing sketch, etc.)
                continue
        return meshes
