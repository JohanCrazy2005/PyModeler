"""Additional parametric features: Pattern, Sweep, Loft, Fillet, Chamfer + FeatureHistory.

PatternFeature implements high-quality instance placement:
- Linear / rectangular: pure translations
- Circular: proper rotation about an arbitrary axis (Rodrigues)
- Path: arc-length sampling (polyline or spline) with true oriented frames
  (tangent + preferred up-vector) so instances follow the path orientation.
"""

from __future__ import annotations

import math
from typing import Any, Optional, Sequence

import numpy as np

from .features_core_a import (
    FeatureValidationError,
    validate_pattern_data,
    validate_sweep_data,
    validate_loft_data,
    validate_fillet_data,
    validate_chamfer_data,
    _new_id,
    _resolve_value,
)
from .mesh import Mesh


def _normalize(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    return v / n if n > 1e-8 else np.array([0.0, 0.0, 1.0])


def _rodrigues(axis: np.ndarray, angle_rad: float) -> np.ndarray:
    """Rotation matrix that rotates by angle_rad around unit axis."""
    k = _normalize(axis)
    K = np.array(
        [
            [0, -k[2], k[1]],
            [k[2], 0, -k[0]],
            [-k[1], k[0], 0],
        ]
    )
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.eye(3) + s * K + (1 - c) * (K @ K)


def _frame_from_tangent(tangent: np.ndarray, up_hint: np.ndarray = np.array([0.0, 0.0, 1.0])) -> np.ndarray:
    """Build an orthonormal frame whose X-axis aligns with the given tangent.

    Returns a 3x3 rotation matrix that maps local +X to the path tangent.
    """
    t = _normalize(tangent)
    # Choose a stable up that is not parallel to tangent
    up = up_hint.copy()
    if abs(np.dot(t, up)) > 0.95:
        up = np.array([0.0, 1.0, 0.0])
    # binormal = t × up, then re-orthogonalize
    b = np.cross(t, up)
    b = _normalize(b)
    n = np.cross(b, t)  # normal
    n = _normalize(n)
    # Columns: X=tangent, Y=normal, Z=binormal (right-handed)
    return np.column_stack([t, n, b])


class PatternFeature:
    """Parametric pattern that duplicates a source mesh with high-quality placement.

    Supports linear, circular, rectangular, and path patterns.
    Path patterns can orient instances to the local tangent frame.
    """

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
        suppress: Optional[list[int]] = None,
        path_points: Optional[list] = None,
        orient_to_path: bool = True,
        closed: bool = False,
        path_sampling: str = "polyline",
        path_segments: Optional[list] = None,
        name: str = "Pattern",
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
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
        self.path_points = path_points
        self.orient_to_path = orient_to_path
        self.closed = closed
        self.path_sampling = path_sampling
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
            "direction": self.direction,
            "operation": self.operation,
            "suppress": self.suppress,
            "orient_to_path": self.orient_to_path,
            "closed": self.closed,
            "path_sampling": self.path_sampling,
        }
        if self.pattern_type == "rectangular":
            data["count_y"] = self.count_y
            data["spacing_y"] = self.spacing_y
            data["direction_y"] = self.direction_y
        if self.pattern_type == "circular":
            data["axis_point"] = self.axis_point
            data["axis_direction"] = self.axis_direction
            data["angle"] = self.angle
        if self.path_points is not None:
            data["path_points"] = self.path_points
        if self.path_segments is not None:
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
            orient_to_path=data.get("orient_to_path", True),
            closed=data.get("closed", False),
            path_sampling=data.get("path_sampling", "polyline"),
            path_segments=data.get("path_segments"),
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
        """Generate the patterned mesh from a source Mesh."""
        count = self.resolved_count(parameters)
        suppress = set(self.suppress or [])
        instances: list[tuple[list, list]] = []  # (verts, faces) offsets

        if self.pattern_type == "linear":
            instances = self._linear_instances(source, count, parameters, suppress)
        elif self.pattern_type == "circular":
            instances = self._circular_instances(source, count, parameters, suppress)
        elif self.pattern_type == "rectangular":
            instances = self._rectangular_instances(source, count, parameters, suppress)
        elif self.pattern_type == "path":
            instances = self._path_instances(source, count, parameters, suppress)
        else:
            raise FeatureValidationError(f"Unknown pattern_type: {self.pattern_type}")

        if not instances:
            # Fallback to single source copy
            return Mesh(vertices=source.vertices, faces=source.faces, name=self.id)

        all_verts: list[list[float]] = []
        all_faces: list[list[int]] = []
        vert_offset = 0
        for verts, faces in instances:
            all_verts.extend(verts)
            all_faces.extend([[idx + vert_offset for idx in face] for face in faces])
            vert_offset += len(verts)

        return Mesh(vertices=all_verts, faces=all_faces, name=self.id)

    def _transform_mesh(self, source: Mesh, R: np.ndarray, t: np.ndarray) -> tuple[list, list]:
        """Apply rotation R and translation t to source mesh vertices."""
        verts = []
        for v in source.vertices:
            p = R @ np.asarray(v, dtype=float) + t
            verts.append(p.tolist())
        return verts, [list(f) for f in source.faces]

    def _linear_instances(self, source: Mesh, count: int, parameters, suppress: set) -> list:
        spacing = self.resolved_spacing(parameters)
        direction = _normalize(np.asarray(self.direction, dtype=float))
        result = []
        for i in range(count):
            if i in suppress:
                continue
            t = direction * (i * spacing)
            result.append(self._transform_mesh(source, np.eye(3), t))
        return result

    def _circular_instances(self, source: Mesh, count: int, parameters, suppress: set) -> list:
        angle_deg = self.resolved_angle(parameters)
        angle_step = math.radians(angle_deg / max(1, count if abs(angle_deg - 360) < 1e-3 else count - 1))
        if abs(angle_deg - 360) < 1e-3:
            # Full circle: even spacing, no duplicate at end
            angle_step = math.radians(angle_deg / count)
        axis = np.asarray(self.axis_direction, dtype=float)
        pivot = np.asarray(self.axis_point, dtype=float)
        result = []
        for i in range(count):
            if i in suppress:
                continue
            theta = angle_step * i
            R = _rodrigues(axis, theta)
            # Rotate around pivot: R @ (p - pivot) + pivot
            # Equivalent to R @ p + (pivot - R @ pivot)
            t = pivot - R @ pivot
            result.append(self._transform_mesh(source, R, t))
        return result

    def _rectangular_instances(self, source: Mesh, count: int, parameters, suppress: set) -> list:
        count_y = self.resolved_count_y(parameters)
        spacing = self.resolved_spacing(parameters)
        spacing_y = self.resolved_spacing_y(parameters)
        dir_x = _normalize(np.asarray(self.direction, dtype=float))
        dir_y = _normalize(np.asarray(self.direction_y, dtype=float))
        result = []
        idx = 0
        for iy in range(count_y):
            for ix in range(count):
                if idx in suppress:
                    idx += 1
                    continue
                t = dir_x * (ix * spacing) + dir_y * (iy * spacing_y)
                result.append(self._transform_mesh(source, np.eye(3), t))
                idx += 1
        return result

    def _sample_path(self, count: int, parameters) -> list[tuple[np.ndarray, np.ndarray]]:
        """Return list of (position, tangent) samples along the path."""
        if self.path_segments:
            return self._sample_segments(count)
        points = self.path_points or [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]]
        pts = [np.asarray(p, dtype=float) for p in points]
        if self.path_sampling == "spline" and len(pts) >= 3:
            return self._sample_spline(pts, count)
        return self._sample_polyline(pts, count)

    def _sample_polyline(self, pts: list[np.ndarray], count: int) -> list[tuple[np.ndarray, np.ndarray]]:
        if self.closed and len(pts) > 2:
            pts = pts + [pts[0]]
        # Cumulative lengths
        segs = []
        total = 0.0
        for i in range(len(pts) - 1):
            d = np.linalg.norm(pts[i + 1] - pts[i])
            segs.append((total, total + d, pts[i], pts[i + 1]))
            total += d
        if total < 1e-8:
            return [(pts[0], np.array([1.0, 0.0, 0.0]))] * count
        samples = []
        for i in range(count):
            s = (i / count) * total if self.closed else (i / max(1, count - 1)) * total
            s = min(s, total - 1e-8)
            matched = False
            for a, b, p0, p1 in segs:
                if a <= s <= b:
                    frac = (s - a) / (b - a) if b > a else 0.0
                    pos = p0 + frac * (p1 - p0)
                    tang = _normalize(p1 - p0)
                    samples.append((pos, tang))
                    matched = True
                    break
            if not matched:
                samples.append((pts[-1], _normalize(pts[-1] - pts[-2])))
        return samples

    def _sample_spline(self, pts: list[np.ndarray], count: int) -> list[tuple[np.ndarray, np.ndarray]]:
        try:
            from scipy.interpolate import CubicSpline
            ts = np.linspace(0, 1, len(pts))
            cs = CubicSpline(ts, pts, bc_type="natural")
            samples = []
            for i in range(count):
                u = i / max(1, count - 1)
                pos = cs(u)
                tang = _normalize(cs(u, 1))  # derivative
                samples.append((pos, tang))
            return samples
        except Exception:
            return self._sample_polyline(pts, count)

    def _sample_segments(self, count: int) -> list[tuple[np.ndarray, np.ndarray]]:
        """Arc-length sampling of mixed line/arc path_segments."""
        # Build dense polyline approximation then sample
        dense = []
        for seg in self.path_segments or []:
            stype = seg.get("type", "line")
            if stype == "line":
                pts = seg.get("points", [])
                if len(pts) >= 2:
                    dense.append(np.asarray(pts[0], dtype=float))
                    dense.append(np.asarray(pts[1], dtype=float))
            elif stype == "arc":
                center = np.asarray(seg.get("center", [0, 0, 0]), dtype=float)
                radius = float(seg.get("radius", 1.0))
                a0 = math.radians(float(seg.get("start_angle", 0.0)))
                a1 = math.radians(float(seg.get("end_angle", 90.0)))
                normal = _normalize(np.asarray(seg.get("normal", [0, 0, 1]), dtype=float))
                # Build local frame in the arc plane
                # Reference X in plane
                ref = np.array([1.0, 0.0, 0.0])
                if abs(np.dot(normal, ref)) > 0.9:
                    ref = np.array([0.0, 1.0, 0.0])
                x_axis = _normalize(np.cross(np.cross(normal, ref), normal))
                y_axis = np.cross(normal, x_axis)
                n_samples = 16
                for k in range(n_samples + 1):
                    ang = a0 + (a1 - a0) * k / n_samples
                    pt = center + radius * (math.cos(ang) * x_axis + math.sin(ang) * y_axis)
                    dense.append(pt)
        if not dense:
            return [(np.zeros(3), np.array([1.0, 0.0, 0.0]))] * count
        # Unique consecutive
        cleaned = [dense[0]]
        for p in dense[1:]:
            if np.linalg.norm(p - cleaned[-1]) > 1e-6:
                cleaned.append(p)
        return self._sample_polyline(cleaned, count)

    def _path_instances(self, source: Mesh, count: int, parameters, suppress: set) -> list:
        samples = self._sample_path(count, parameters)
        result = []
        for i, (pos, tang) in enumerate(samples):
            if i in suppress:
                continue
            if self.orient_to_path:
                R = _frame_from_tangent(tang)
            else:
                R = np.eye(3)
            result.append(self._transform_mesh(source, R, pos))
        return result


class FeatureHistory:
    """Minimal FeatureHistory that stores feature dicts and can recompute meshes."""

    def __init__(self, features: Optional[list] = None, name: str = "History", id: Optional[str] = None):
        self.id = id or _new_id("hist")
        self.name = name
        self.features: list[dict] = list(features or [])

    def add(self, feature_dict: dict) -> None:
        self.features.append(feature_dict)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "features": self.features}

    @classmethod
    def from_dict(cls, data: dict) -> "FeatureHistory":
        return cls(features=data.get("features", []), name=data.get("name", "History"), id=data.get("id"))

    def active_features(self) -> list[dict]:
        return [f for f in self.features if not f.get("suppressed", False)]

    def recompute_meshes(self, sketches: dict, parameters=None) -> dict[str, Mesh]:
        """Very basic recompute: only supports Extrude + Pattern for now.

        Other feature types return an empty mesh placeholder so callers do not crash.
        """
        from .features_core_a import ExtrudeFeature

        meshes: dict[str, Mesh] = {}
        for fdict in self.active_features():
            ftype = fdict.get("type")
            fid = fdict.get("id", "feat")
            try:
                if ftype == "extrude":
                    feat = ExtrudeFeature.from_dict(fdict)
                    sketch = sketches.get(feat.sketch_id)
                    if sketch is not None:
                        meshes[fid] = feat.generate_mesh(sketch, parameters)
                elif ftype == "pattern":
                    feat = PatternFeature.from_dict(fdict)
                    source = meshes.get(feat.source_feature_id)
                    if source is not None:
                        meshes[fid] = feat.generate_mesh(source, parameters)
                else:
                    # Placeholder so history does not break
                    meshes[fid] = Mesh(vertices=[[0, 0, 0]], faces=[[0, 0, 0]], name=fid)
            except Exception:
                meshes[fid] = Mesh(vertices=[[0, 0, 0]], faces=[[0, 0, 0]], name=fid)
        return meshes


# ---------------------------------------------------------------------------
# Minimal stubs so imports and basic construction succeed
# ---------------------------------------------------------------------------

class SweepFeature:
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id") or _new_id("sweep")
        self.type = "sweep"
        self.name = kwargs.get("name", "Sweep")

    def to_dict(self) -> dict:
        return {"id": self.id, "type": self.type, "name": self.name}

    @classmethod
    def from_dict(cls, data: dict) -> "SweepFeature":
        return cls(id=data.get("id"), name=data.get("name"))

    def generate_mesh(self, *args, **kwargs) -> Mesh:
        return Mesh(vertices=[[0, 0, 0]], faces=[[0, 0, 0]], name=self.id)


class LoftFeature:
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id") or _new_id("loft")
        self.type = "loft"
        self.name = kwargs.get("name", "Loft")

    def to_dict(self) -> dict:
        return {"id": self.id, "type": self.type, "name": self.name}

    @classmethod
    def from_dict(cls, data: dict) -> "LoftFeature":
        return cls(id=data.get("id"), name=data.get("name"))

    def generate_mesh(self, *args, **kwargs) -> Mesh:
        return Mesh(vertices=[[0, 0, 0]], faces=[[0, 0, 0]], name=self.id)


class FilletFeature:
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id") or _new_id("fillet")
        self.type = "fillet"
        self.name = kwargs.get("name", "Fillet")

    def to_dict(self) -> dict:
        return {"id": self.id, "type": self.type, "name": self.name}

    @classmethod
    def from_dict(cls, data: dict) -> "FilletFeature":
        return cls(id=data.get("id"), name=data.get("name"))


class ChamferFeature:
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id") or _new_id("chamfer")
        self.type = "chamfer"
        self.name = kwargs.get("name", "Chamfer")

    def to_dict(self) -> dict:
        return {"id": self.id, "type": self.type, "name": self.name}

    @classmethod
    def from_dict(cls, data: dict) -> "ChamferFeature":
        return cls(id=data.get("id"), name=data.get("name"))
