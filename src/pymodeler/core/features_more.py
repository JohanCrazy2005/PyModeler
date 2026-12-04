"""Additional parametric features: Fillet, Chamfer, Sweep, Loft, Pattern, FeatureHistory.

PatternFeature is fully implemented for linear / circular / rectangular (and basic path).
Other features remain minimal stubs that return placeholder meshes so the application stays runnable.
"""
from __future__ import annotations

import math
import uuid
from typing import Any, Dict, List, Optional, Sequence

from .features_core import FeatureValidationError, _new_id, _resolve_value
from .mesh import Mesh, create_cube


class _BaseFeature:
    """Common base for schema-driven features."""

    feature_type: str = "base"

    def __init__(self, **kwargs):
        self.id = kwargs.get("id") or _new_id(self.feature_type)
        self.name = kwargs.get("name", self.feature_type.capitalize())
        self._data = dict(kwargs)
        self._data["id"] = self.id
        self._data["type"] = self.feature_type
        self._data["name"] = self.name

    def to_dict(self) -> Dict[str, Any]:
        return dict(self._data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        return cls(**data)

    def generate_mesh(self, context: Optional[Dict] = None) -> Optional[Mesh]:
        """Return a simple mesh so downstream code does not crash."""
        return create_cube(size=1.0)


class FilletFeature(_BaseFeature):
    feature_type = "fillet"


class ChamferFeature(_BaseFeature):
    feature_type = "chamfer"


class SweepFeature(_BaseFeature):
    feature_type = "sweep"

    def generate_mesh(self, context: Optional[Dict] = None) -> Optional[Mesh]:
        return create_cube(size=2.0)


class LoftFeature(_BaseFeature):
    feature_type = "loft"

    def generate_mesh(self, context: Optional[Dict] = None) -> Optional[Mesh]:
        return create_cube(size=1.5)


class PatternFeature:
    """Duplicates a source mesh linearly, circularly, rectangularly, or along a path.

    generate_mesh(source_mesh) returns a combined Mesh containing the transformed instances.
    Supports suppress lists. Parameter resolution is available for numeric fields.
    """

    feature_type = "pattern"

    def __init__(
        self,
        source_feature_id: str,
        pattern_type: str = "linear",
        count: int | str = 2,
        spacing: float | str = 10.0,
        direction: Optional[Sequence[float]] = None,
        count_y: int | str = 1,
        spacing_y: float | str = 10.0,
        direction_y: Optional[Sequence[float]] = None,
        axis_point: Optional[Sequence[float]] = None,
        axis_direction: Optional[Sequence[float]] = None,
        angle: float | str = 360.0,
        operation: str = "new",
        suppress: Optional[List[int]] = None,
        path_points: Optional[List[Sequence[float]]] = None,
        path_segments: Optional[List[Dict[str, Any]]] = None,
        orient_to_path: bool = True,
        closed: bool = False,
        path_sampling: str = "polyline",
        name: str = "Pattern",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        if pattern_type not in ("linear", "circular", "rectangular", "path"):
            raise FeatureValidationError(f"Unknown pattern_type: {pattern_type}")
        self.id = id or _new_id("pattern")
        self.type = "pattern"
        self.name = name
        self.source_feature_id = source_feature_id
        self.pattern_type = pattern_type
        self.count = count
        self.spacing = spacing
        self.direction = list(direction) if direction is not None else [1.0, 0.0, 0.0]
        self.count_y = count_y
        self.spacing_y = spacing_y
        self.direction_y = list(direction_y) if direction_y is not None else [0.0, 1.0, 0.0]
        self.axis_point = list(axis_point) if axis_point is not None else [0.0, 0.0, 0.0]
        self.axis_direction = list(axis_direction) if axis_direction is not None else [0.0, 0.0, 1.0]
        self.angle = angle
        self.operation = operation
        self.suppress = list(suppress) if suppress is not None else []
        self.path_points = [list(p) for p in path_points] if path_points else None
        self.path_segments = list(path_segments) if path_segments else None
        self.orient_to_path = bool(orient_to_path)
        self.closed = bool(closed)
        self.path_sampling = path_sampling if path_sampling in ("polyline", "spline") else "polyline"
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "source_feature_id": self.source_feature_id,
            "pattern_type": self.pattern_type,
            "count": self.count,
            "spacing": self.spacing,
            "direction": self.direction,
            "count_y": self.count_y,
            "spacing_y": self.spacing_y,
            "direction_y": self.direction_y,
            "axis_point": self.axis_point,
            "axis_direction": self.axis_direction,
            "angle": self.angle,
            "operation": self.operation,
            "suppress": self.suppress,
            "orient_to_path": self.orient_to_path,
            "closed": self.closed,
            "path_sampling": self.path_sampling,
        }
        if self.path_points is not None:
            data["path_points"] = self.path_points
        if self.path_segments is not None:
            data["path_segments"] = self.path_segments
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        from .features_core import validate_pattern_data
        validate_pattern_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PatternFeature":
        return cls(
            source_feature_id=data["source_feature_id"],
            pattern_type=data.get("pattern_type", "linear"),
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
            suppress=data.get("suppress", []),
            path_points=data.get("path_points"),
            path_segments=data.get("path_segments"),
            orient_to_path=data.get("orient_to_path", True),
            closed=data.get("closed", False),
            path_sampling=data.get("path_sampling", "polyline"),
            name=data.get("name", "Pattern"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def resolved_count(self, parameters=None) -> int:
        return max(2, int(_resolve_value(self.count, parameters, 2)))

    def resolved_spacing(self, parameters=None) -> float:
        return float(_resolve_value(self.spacing, parameters, 10.0))

    def resolved_count_y(self, parameters=None) -> int:
        return max(1, int(_resolve_value(self.count_y, parameters, 1)))

    def resolved_spacing_y(self, parameters=None) -> float:
        return float(_resolve_value(self.spacing_y, parameters, 10.0))

    def resolved_angle(self, parameters=None) -> float:
        return float(_resolve_value(self.angle, parameters, 360.0))

    def generate_mesh(self, source: Mesh, parameters=None) -> Mesh:
        """Return a combined mesh of all non-suppressed instances."""
        if not isinstance(source, Mesh):
            raise FeatureValidationError("generate_mesh requires a Mesh source")
        suppress = set(self.suppress or [])
        instances: List[Mesh] = []

        if self.pattern_type == "linear":
            instances = self._linear_instances(source, suppress, parameters)
        elif self.pattern_type == "circular":
            instances = self._circular_instances(source, suppress, parameters)
        elif self.pattern_type == "rectangular":
            instances = self._rectangular_instances(source, suppress, parameters)
        elif self.pattern_type == "path":
            instances = self._path_instances(source, suppress, parameters)
        else:
            instances = [source]

        if not instances:
            # Fallback to original if everything suppressed
            return source

        return self._combine_meshes(instances, name=self.id)

    def _linear_instances(self, source: Mesh, suppress: set, parameters) -> List[Mesh]:
        count = self.resolved_count(parameters)
        spacing = self.resolved_spacing(parameters)
        direction = self._unit(self.direction)
        result = []
        for i in range(count):
            if i in suppress:
                continue
            offset = [spacing * i * d for d in direction]
            result.append(self._translate(source, offset))
        return result

    def _circular_instances(self, source: Mesh, suppress: set, parameters) -> List[Mesh]:
        count = self.resolved_count(parameters)
        angle_deg = self.resolved_angle(parameters)
        axis = self._unit(self.axis_direction)
        origin = self.axis_point
        result = []
        for i in range(count):
            if i in suppress:
                continue
            theta = math.radians(angle_deg * i / max(1, count if abs(angle_deg - 360) < 1e-3 else count - 1))
            result.append(self._rotate_around_axis(source, origin, axis, theta))
        return result

    def _rectangular_instances(self, source: Mesh, suppress: set, parameters) -> List[Mesh]:
        cx = self.resolved_count(parameters)
        cy = self.resolved_count_y(parameters)
        sx = self.resolved_spacing(parameters)
        sy = self.resolved_spacing_y(parameters)
        dx = self._unit(self.direction)
        dy = self._unit(self.direction_y)
        result = []
        for iy in range(cy):
            for ix in range(cx):
                idx = iy * cx + ix
                if idx in suppress:
                    continue
                offset = [sx * ix * dx[k] + sy * iy * dy[k] for k in range(3)]
                result.append(self._translate(source, offset))
        return result

    def _path_instances(self, source: Mesh, suppress: set, parameters) -> List[Mesh]:
        """Path pattern: place instances at evenly spaced points along path_points or path_segments.

        Supports closed loops, polyline/spline sampling, and mixed line+arc segments.
        When orient_to_path is True, each instance is rotated so its local +X aligns with the path tangent.
        """
        count = self.resolved_count(parameters)
        if self.path_segments:
            samples, tangents = self._sample_path_segments(self.path_segments, count, closed=self.closed)
        else:
            pts = self.path_points or [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]]
            if len(pts) < 2:
                return [source]
            samples, tangents = self._sample_path(pts, count, closed=self.closed, sampling=self.path_sampling)
        result = []
        for i, (pt, tangent) in enumerate(zip(samples, tangents)):
            if i in suppress:
                continue
            inst = source
            if self.orient_to_path and any(abs(t) > 1e-6 for t in tangent):
                # Rotate so local +X maps to the unit tangent
                inst = self._align_to_direction(inst, [1.0, 0.0, 0.0], tangent)
            result.append(self._translate(inst, pt))
        return result

    def _sample_path_segments(self, segments: List[Dict[str, Any]], n: int, closed: bool = False):
        """Sample n points with tangents along mixed line/arc segments.

        Each segment is either a line (2 points) or an arc (center+radius+angles or 3 points).
        Sampling is proportional to arc length. closed is ignored for segments (caller should close explicitly if needed).
        """
        if n <= 0:
            return [], []
        # Build cumulative length and segment evaluators
        segs = []
        total_len = 0.0
        for seg in segments:
            stype = seg.get("type", "line")
            if stype == "line":
                pts = seg.get("points") or []
                if len(pts) < 2:
                    continue
                a, b = pts[0], pts[1]
                length = math.dist(a, b)
                if length < 1e-9:
                    continue
                segs.append({"type": "line", "a": a, "b": b, "length": length, "start": total_len})
                total_len += length
            elif stype == "arc":
                # Prefer center/radius/angles
                center = seg.get("center")
                radius = seg.get("radius")
                sa = seg.get("start_angle")
                ea = seg.get("end_angle")
                normal = seg.get("normal") or [0.0, 0.0, 1.0]
                if center is not None and radius is not None and sa is not None and ea is not None:
                    # Compute arc length
                    sweep = abs(float(ea) - float(sa)) % 360.0
                    if sweep > 180.0:
                        sweep = 360.0 - sweep
                    length = math.radians(sweep) * float(radius)
                    if length < 1e-9:
                        continue
                    segs.append({
                        "type": "arc",
                        "center": center,
                        "radius": float(radius),
                        "start_angle": float(sa),
                        "end_angle": float(ea),
                        "normal": self._unit(normal),
                        "length": length,
                        "start": total_len,
                    })
                    total_len += length
                else:
                    # Fallback: treat as polyline through points if given
                    pts = seg.get("points") or []
                    for i in range(1, len(pts)):
                        a, b = pts[i-1], pts[i]
                        length = math.dist(a, b)
                        if length > 1e-9:
                            segs.append({"type": "line", "a": a, "b": b, "length": length, "start": total_len})
                            total_len += length
        if total_len < 1e-9 or not segs:
            # Degenerate
            p0 = [0.0, 0.0, 0.0]
            if segments and segments[0].get("points"):
                p0 = list(segments[0]["points"][0])
            return [p0] * n, [[1.0, 0.0, 0.0]] * n

        samples = []
        tangents = []
        for i in range(n):
            t = (i / n) if closed else (i / max(1, n - 1))
            target = min(t * total_len, total_len - 1e-9)
            # Find segment that contains target
            chosen = segs[-1]
            for seg in segs:
                if target <= seg["start"] + seg["length"] + 1e-6:
                    chosen = seg
                    break
            local_t = (target - chosen["start"]) / chosen["length"] if chosen["length"] > 1e-9 else 0.0
            local_t = max(0.0, min(1.0, local_t))
            if chosen["type"] == "line":
                a, b = chosen["a"], chosen["b"]
                pt = [a[k] + local_t * (b[k] - a[k]) for k in range(3)]
                dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                tang = self._unit([dx, dy, dz])
            else:
                # Arc: interpolate angle
                sa = math.radians(chosen["start_angle"])
                ea = math.radians(chosen["end_angle"])
                # Ensure consistent direction (shortest or as given)
                delta = ea - sa
                # Normalize delta to (-pi, pi] roughly, but honor the given sweep direction
                ang = sa + local_t * delta
                nrm = chosen["normal"]
                # Local X in plane perpendicular to normal
                lx = [1.0, 0.0, 0.0] if abs(nrm[0]) < 0.9 else [0.0, 1.0, 0.0]
                dot = sum(lx[k] * nrm[k] for k in range(3))
                lx = self._unit([lx[k] - dot * nrm[k] for k in range(3)])
                ly = [
                    nrm[1] * lx[2] - nrm[2] * lx[1],
                    nrm[2] * lx[0] - nrm[0] * lx[2],
                    nrm[0] * lx[1] - nrm[1] * lx[0],
                ]
                c = chosen["center"]
                r = chosen["radius"]
                pt = [
                    c[0] + r * (math.cos(ang) * lx[0] + math.sin(ang) * ly[0]),
                    c[1] + r * (math.cos(ang) * lx[1] + math.sin(ang) * ly[1]),
                    c[2] + r * (math.cos(ang) * lx[2] + math.sin(ang) * ly[2]),
                ]
                # Tangent direction
                tang = self._unit([
                    -math.sin(ang) * lx[0] + math.cos(ang) * ly[0],
                    -math.sin(ang) * lx[1] + math.cos(ang) * ly[1],
                    -math.sin(ang) * lx[2] + math.cos(ang) * ly[2],
                ])
            samples.append(pt)
            tangents.append(tang)
        return samples, tangents

    def _sample_path(self, pts: List[List[float]], n: int, closed: bool = False, sampling: str = "polyline"):
        """Return (samples, tangents) for the given path.

        closed: treat as a loop (last connects to first).
        sampling: 'polyline' or 'spline' (cubic via scipy when available).
        """
        if sampling == "spline" and len(pts) >= 3:
            try:
                return self._sample_spline(pts, n, closed=closed)
            except Exception:
                # Fallback to polyline on any spline failure
                pass
        return self._sample_polyline_with_tangents(pts, n, closed=closed)

    def _sample_spline(self, pts: List[List[float]], n: int, closed: bool = False):
        """Cubic spline sampling using scipy.interpolate."""
        import numpy as np
        from scipy.interpolate import splprep, splev

        arr = np.asarray(pts, dtype=float)
        if closed and not np.allclose(arr[0], arr[-1]):
            arr = np.vstack([arr, arr[0]])
        # Parameterize by chord length
        diffs = np.diff(arr, axis=0)
        seglens = np.linalg.norm(diffs, axis=1)
        u = np.concatenate([[0.0], np.cumsum(seglens)])
        total = u[-1] or 1.0
        u /= total
        # Fit periodic spline if closed
        k = min(3, len(arr) - 1)
        tck, _ = splprep([arr[:, 0], arr[:, 1], arr[:, 2]], u=u, s=0, k=k, per=closed)
        # Sample n points (for closed, evenly over the full period, avoiding exact duplicate end)
        if closed:
            us = np.linspace(0.0, 1.0, n, endpoint=False)
        else:
            us = np.linspace(0.0, 1.0, n)
        xyz = splev(us, tck)
        samples = [[float(xyz[0][i]), float(xyz[1][i]), float(xyz[2][i])] for i in range(n)]
        # Tangents from derivative
        dxyz = splev(us, tck, der=1)
        tangents = []
        for i in range(n):
            tangents.append(self._unit([float(dxyz[0][i]), float(dxyz[1][i]), float(dxyz[2][i])]))
        return samples, tangents

    def _sample_polyline_with_tangents(self, pts: List[List[float]], n: int, closed: bool = False):
        """Return (samples, tangents) where tangents are unit vectors along the path.

        If closed, the path loops back to the start; n samples are placed evenly
        over the full loop length (endpoint not duplicated).
        """
        work = [list(p) for p in pts]
        if closed and (len(work) < 2 or work[0] != work[-1]):
            work.append(work[0])
        if n <= 1:
            return [work[0]], [[1.0, 0.0, 0.0]]
        lengths = [0.0]
        for i in range(1, len(work)):
            d = math.dist(work[i - 1], work[i])
            lengths.append(lengths[-1] + d)
        total = lengths[-1] or 1.0
        samples = []
        tangents = []
        # For closed paths sample over [0, 1) to avoid duplicating the start/end
        denom = n if closed else max(1, n - 1)
        for i in range(n):
            t = i / denom
            target = t * total
            for j in range(1, len(lengths)):
                if lengths[j] >= target or j == len(lengths) - 1:
                    seg_len = lengths[j] - lengths[j - 1]
                    local = (target - lengths[j - 1]) / seg_len if seg_len > 1e-9 else 0.0
                    a, b = work[j - 1], work[j]
                    samples.append([a[k] + local * (b[k] - a[k]) for k in range(3)])
                    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                    tangents.append(self._unit([dx, dy, dz]))
                    break
        return samples, tangents

    @staticmethod
    def _align_to_direction(mesh: Mesh, from_dir: Sequence[float], to_dir: Sequence[float]) -> Mesh:
        """Rotate mesh so that from_dir maps to to_dir (minimal rotation, around origin)."""
        f = PatternFeature._unit(from_dir)
        t = PatternFeature._unit(to_dir)
        # Axis = f × t
        ax = f[1] * t[2] - f[2] * t[1]
        ay = f[2] * t[0] - f[0] * t[2]
        az = f[0] * t[1] - f[1] * t[0]
        axis_len = math.sqrt(ax * ax + ay * ay + az * az)
        if axis_len < 1e-8:
            # Already aligned or opposite
            if sum(a * b for a, b in zip(f, t)) > 0:
                return mesh  # already aligned
            # 180° around a perpendicular
            # Pick a perpendicular axis
            perp = [1.0, 0.0, 0.0] if abs(f[0]) < 0.9 else [0.0, 1.0, 0.0]
            ax, ay, az = PatternFeature._unit([
                f[1] * perp[2] - f[2] * perp[1],
                f[2] * perp[0] - f[0] * perp[2],
                f[0] * perp[1] - f[1] * perp[0],
            ])
            theta = math.pi
        else:
            ax, ay, az = ax / axis_len, ay / axis_len, az / axis_len
            dot = sum(a * b for a, b in zip(f, t))
            theta = math.acos(max(-1.0, min(1.0, dot)))
        return PatternFeature._rotate_around_axis(mesh, [0.0, 0.0, 0.0], [ax, ay, az], theta)

    @staticmethod
    def _unit(v: Sequence[float]) -> List[float]:
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / n for x in v]

    @staticmethod
    def _translate(mesh: Mesh, offset: Sequence[float]) -> Mesh:
        verts = [[v[0] + offset[0], v[1] + offset[1], v[2] + offset[2]] for v in mesh.vertices]
        return Mesh(vertices=verts, faces=mesh.faces, name=mesh.name)

    @staticmethod
    def _rotate_around_axis(mesh: Mesh, origin: Sequence[float], axis: Sequence[float], theta: float) -> Mesh:
        # Rodrigues formula
        ax, ay, az = axis
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)
        verts = []
        for v in mesh.vertices:
            p = [v[0] - origin[0], v[1] - origin[1], v[2] - origin[2]]
            # k × p
            kx = ay * p[2] - az * p[1]
            ky = az * p[0] - ax * p[2]
            kz = ax * p[1] - ay * p[0]
            # (k × p) × k = ... simplified Rodrigues
            dot = ax * p[0] + ay * p[1] + az * p[2]
            rx = p[0] * cos_t + kx * sin_t + ax * dot * (1 - cos_t)
            ry = p[1] * cos_t + ky * sin_t + ay * dot * (1 - cos_t)
            rz = p[2] * cos_t + kz * sin_t + az * dot * (1 - cos_t)
            verts.append([rx + origin[0], ry + origin[1], rz + origin[2]])
        return Mesh(vertices=verts, faces=mesh.faces, name=mesh.name)

    @staticmethod
    def _combine_meshes(meshes: List[Mesh], name: str = "Pattern") -> Mesh:
        if not meshes:
            return create_cube(size=1.0, name=name)
        all_verts: List[List[float]] = []
        all_faces: List[List[int]] = []
        offset = 0
        for m in meshes:
            all_verts.extend(m.vertices)
            for f in m.faces:
                all_faces.append([idx + offset for idx in f])
            offset += len(m.vertices)
        return Mesh(vertices=all_verts, faces=all_faces, name=name)


class FeatureHistory:
    """Ordered timeline of features with rollback support."""

    def __init__(self, name: str = "Feature History", features: Optional[List] = None, id: Optional[str] = None):
        self.id = id or _new_id("hist")
        self.name = name
        self.features: List[Any] = list(features or [])
        self.rollback_marker: Optional[int] = None

    def add(self, feature) -> None:
        self.features.append(feature)

    def active_features(self) -> List[Any]:
        if self.rollback_marker is None:
            return list(self.features)
        return self.features[: max(0, self.rollback_marker)]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "features": [f.to_dict() if hasattr(f, "to_dict") else f for f in self.features],
            "rollback_marker": self.rollback_marker,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeatureHistory":
        feats = []
        for fdata in data.get("features", []):
            feat = _feature_from_dict(fdata)
            if feat is not None:
                feats.append(feat)
        hist = cls(name=data.get("name", "Feature History"), features=feats, id=data.get("id"))
        hist.rollback_marker = data.get("rollback_marker")
        return hist

    def recompute_meshes(self, sketches: Dict[str, Any], parameters=None) -> Dict[str, Mesh]:
        """Recompute meshes for active features. Returns {feature_id: Mesh}."""
        meshes: Dict[str, Mesh] = {}
        for feat in self.active_features():
            try:
                if hasattr(feat, "generate_mesh"):
                    if isinstance(feat, PatternFeature):
                        src_id = feat.source_feature_id
                        src_mesh = meshes.get(src_id)
                        if src_mesh is None:
                            continue
                        meshes[feat.id] = feat.generate_mesh(src_mesh, parameters)
                    else:
                        # Extrude / Revolve / Hole / etc. expect sketch or context
                        sketch = None
                        if hasattr(feat, "sketch_id"):
                            sketch = sketches.get(feat.sketch_id)
                        if sketch is not None:
                            meshes[feat.id] = feat.generate_mesh(sketch, parameters)
                        else:
                            meshes[feat.id] = feat.generate_mesh(None)
            except Exception:
                # Keep runnable
                meshes[feat.id] = create_cube(size=1.0, name=getattr(feat, "id", "err"))
        return meshes


def _feature_from_dict(data: Dict[str, Any]):
    """Reconstruct a feature object from its dict representation."""
    if not isinstance(data, dict):
        return None
    ftype = data.get("type")
    try:
        if ftype == "extrude":
            from .features_core import ExtrudeFeature
            return ExtrudeFeature.from_dict(data)
        if ftype == "revolve":
            from .features_core import RevolveFeature
            return RevolveFeature.from_dict(data)
        if ftype == "hole":
            from .features_core import HoleFeature
            return HoleFeature.from_dict(data)
        if ftype == "pattern":
            return PatternFeature.from_dict(data)
        if ftype == "sweep":
            return SweepFeature.from_dict(data)
        if ftype == "loft":
            return LoftFeature.from_dict(data)
        if ftype == "fillet":
            return FilletFeature.from_dict(data)
        if ftype == "chamfer":
            return ChamferFeature.from_dict(data)
        if ftype == "shell":
            from .shell_feature import ShellFeature
            return ShellFeature.from_dict(data)
    except Exception:
        return None
    return None
