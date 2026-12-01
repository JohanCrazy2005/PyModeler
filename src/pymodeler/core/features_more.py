"""Additional features: Fillet, Chamfer, Shell, FeatureHistory."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .mesh import Mesh
from .parameters import ParameterStore
from .features_core import (
    validate_sweep_data,
    validate_loft_data,
    validate_pattern_data,
    FeatureValidationError,
    validate_fillet_data,
    validate_chamfer_data,
    validate_history_data,
    _new_id,
    _resolve_value,
)
from .shell_feature import ShellFeature  # noqa: F401


class FilletFeature:
    def __init__(self, radius: float | str = 1.0, name: str = "Fillet", edges=None, operation: str = "modify", metadata=None, id=None):
        self.id = id or _new_id("fillet")
        self.type = "fillet"
        self.name = name
        self.radius = radius
        self.edges = edges or []
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data = {"id": self.id, "type": self.type, "name": self.name, "radius": self.radius, "edges": self.edges, "operation": self.operation}
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_fillet_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "FilletFeature":
        validate_fillet_data(data)
        return cls(radius=data["radius"], name=data.get("name", "Fillet"), edges=data.get("edges"), operation=data.get("operation", "modify"), metadata=data.get("metadata"), id=data.get("id"))

    def resolved_radius(self, parameters=None) -> float:
        return _resolve_value(self.radius, parameters, 1.0)

    def apply_to_mesh(self, mesh: Mesh, parameters=None) -> Mesh:
        return mesh


class ChamferFeature:
    def __init__(self, distance: float | str = 1.0, name: str = "Chamfer", edges=None, mode: str = "equal", secondary=None, operation: str = "modify", metadata=None, id=None):
        self.id = id or _new_id("chamfer")
        self.type = "chamfer"
        self.name = name
        self.distance = distance
        self.edges = edges or []
        self.mode = mode
        self.secondary = secondary
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data = {"id": self.id, "type": self.type, "name": self.name, "distance": self.distance, "edges": self.edges, "mode": self.mode, "operation": self.operation}
        if self.secondary is not None:
            data["secondary"] = self.secondary
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_chamfer_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "ChamferFeature":
        validate_chamfer_data(data)
        return cls(distance=data["distance"], name=data.get("name", "Chamfer"), edges=data.get("edges"), mode=data.get("mode", "equal"), secondary=data.get("secondary"), operation=data.get("operation", "modify"), metadata=data.get("metadata"), id=data.get("id"))

    def apply_to_mesh(self, mesh: Mesh, parameters=None) -> Mesh:
        return mesh


class FeatureHistory:
    def __init__(self, features=None, name: str = "Feature History", rollback_marker=None, metadata=None, id=None):
        self.id = id or _new_id("hist")
        self.name = name
        self.features: List[dict] = features or []
        self.rollback_marker = rollback_marker
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data = {"id": self.id, "name": self.name, "features": self.features}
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
        return cls(features=data.get("features"), name=data.get("name", "Feature History"), rollback_marker=data.get("rollback_marker"), metadata=data.get("metadata"), id=data.get("id"))

    def add(self, feature_dict: dict) -> None:
        self.features.append(feature_dict)
        self.validate()

    def active_features(self) -> List[dict]:
        if self.rollback_marker is None:
            return list(self.features)
        marker = max(0, min(self.rollback_marker, len(self.features)))
        return self.features[:marker]

    def recompute_meshes(self, sketches: dict, parameters=None) -> Dict[str, Mesh]:
        from .features import ExtrudeFeature, RevolveFeature, HoleFeature, SweepFeature, LoftFeature, PatternFeature
        result: Dict[str, Mesh] = {}
        for fdict in self.active_features():
            ftype = fdict.get("type")
            fid = fdict.get("id", "feat")
            try:
                if ftype == "extrude":
                    feat = ExtrudeFeature.from_dict(fdict)
                    sketch = sketches.get(feat.sketch_id)
                    if sketch:
                        result[fid] = feat.generate_mesh(sketch, parameters)
                elif ftype == "revolve":
                    feat = RevolveFeature.from_dict(fdict)
                    sketch = sketches.get(feat.sketch_id)
                    if sketch:
                        result[fid] = feat.generate_mesh(sketch, parameters)
                elif ftype == "hole":
                    feat = HoleFeature.from_dict(fdict)
                    result[fid] = feat.generate_mesh(parameters)
                elif ftype == "sweep":
                    feat = SweepFeature.from_dict(fdict)
                    sketch = sketches.get(feat.sketch_id)
                    if sketch:
                        result[fid] = feat.generate_mesh(sketch, parameters)
                elif ftype == "loft":
                    feat = LoftFeature.from_dict(fdict)
                    section_sketches = [sketches.get(sid) for sid in feat.sketch_ids]
                    if all(section_sketches):
                        result[fid] = feat.generate_mesh(section_sketches, parameters)
                elif ftype == "pattern":
                    feat = PatternFeature.from_dict(fdict)
                    source_mesh = result.get(feat.source_feature_id)
                    if source_mesh is not None:
                        result[fid] = feat.generate_mesh(source_mesh, parameters)
            except Exception:
                continue
        return result


class SweepFeature:
    """Sweep a sketch profile along a path (straight, polyline, or arc) with optional twist and proper orientation."""

    def __init__(
        self,
        sketch_id: str,
        distance: float | str = 1.0,
        name: str = "Sweep",
        direction=None,
        path_points=None,
        path_type: str = "polyline",
        arc_center=None,
        arc_radius: float | str | None = None,
        arc_start_angle: float | str = 0.0,
        arc_sweep_angle: float | str = 90.0,
        arc_axis=None,
        arc_segments: int = 16,
        twist: float | str = 0.0,
        operation: str = "new",
        segments: int = 1,
        metadata=None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("sweep")
        self.type = "sweep"
        self.name = name
        self.sketch_id = sketch_id
        self.distance = distance
        self.direction = direction or [0.0, 0.0, 1.0]
        self.path_points = path_points
        self.path_type = path_type if path_type in ("polyline", "arc") else "polyline"
        self.arc_center = arc_center or [0.0, 0.0, 0.0]
        self.arc_radius = arc_radius
        self.arc_start_angle = arc_start_angle
        self.arc_sweep_angle = arc_sweep_angle
        self.arc_axis = arc_axis or [0.0, 0.0, 1.0]
        self.arc_segments = max(2, min(128, arc_segments))
        self.twist = twist
        self.operation = operation
        self.segments = segments
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "sketch_id": self.sketch_id,
            "distance": self.distance,
            "direction": self.direction,
            "path_type": self.path_type,
            "operation": self.operation,
            "segments": self.segments,
        }
        if self.path_points is not None:
            data["path_points"] = self.path_points
        if self.path_type == "arc":
            data["arc_center"] = self.arc_center
            data["arc_radius"] = self.arc_radius
            data["arc_start_angle"] = self.arc_start_angle
            data["arc_sweep_angle"] = self.arc_sweep_angle
            data["arc_axis"] = self.arc_axis
            data["arc_segments"] = self.arc_segments
        if self.twist not in (0, 0.0, "0", "0.0"):
            data["twist"] = self.twist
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
            distance=data.get("distance", 1.0),
            name=data.get("name", "Sweep"),
            direction=data.get("direction"),
            path_points=data.get("path_points"),
            path_type=data.get("path_type", "polyline"),
            arc_center=data.get("arc_center"),
            arc_radius=data.get("arc_radius"),
            arc_start_angle=data.get("arc_start_angle", 0.0),
            arc_sweep_angle=data.get("arc_sweep_angle", 90.0),
            arc_axis=data.get("arc_axis"),
            arc_segments=data.get("arc_segments", 16),
            twist=data.get("twist", 0.0),
            operation=data.get("operation", "new"),
            segments=data.get("segments", 1),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def resolved_distance(self, parameters=None) -> float:
        return _resolve_value(self.distance, parameters, 1.0)

    def resolved_arc_radius(self, parameters=None) -> float:
        return _resolve_value(self.arc_radius, parameters, 10.0) if self.arc_radius is not None else 10.0

    def resolved_arc_start_angle(self, parameters=None) -> float:
        return _resolve_value(self.arc_start_angle, parameters, 0.0)

    def resolved_arc_sweep_angle(self, parameters=None) -> float:
        return _resolve_value(self.arc_sweep_angle, parameters, 90.0)

    def resolved_twist(self, parameters=None) -> float:
        return _resolve_value(self.twist, parameters, 0.0)

    def generate_mesh(self, sketch: Sketch, parameters=None) -> Mesh:
        from .sketch import extract_simple_profiles
        profiles = extract_simple_profiles(sketch)
        if not profiles:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        prof = profiles[0]
        if prof["type"] != "polygon" or not prof.get("points"):
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        pts2d = prof["points"]  # list of (x, y)
        path = self._build_path(parameters)
        if len(path) < 2:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)
        return self._sweep_along_path(pts2d, path, parameters)

    def _build_path(self, parameters=None):
        if self.path_type == "arc":
            return self._build_arc_path(parameters)
        if self.path_points and len(self.path_points) >= 2:
            return self.path_points
        # Straight
        dist = self.resolved_distance(parameters)
        dir_vec = self.direction
        length = (dir_vec[0]**2 + dir_vec[1]**2 + dir_vec[2]**2) ** 0.5
        if length < 1e-8:
            dir_vec = [0.0, 0.0, 1.0]
            length = 1.0
        unit = [d / length for d in dir_vec]
        end = [unit[0] * dist, unit[1] * dist, unit[2] * dist]
        return [[0.0, 0.0, 0.0], end]

    def _build_arc_path(self, parameters=None):
        import math
        import numpy as np
        radius = self.resolved_arc_radius(parameters)
        start_deg = self.resolved_arc_start_angle(parameters)
        sweep_deg = self.resolved_arc_sweep_angle(parameters)
        if abs(sweep_deg) < 1e-3 or radius <= 0:
            return [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]
        segs = self.arc_segments
        axis = np.asarray(self.arc_axis, dtype=float)
        axis_norm = np.linalg.norm(axis)
        if axis_norm < 1e-8:
            axis = np.array([0.0, 0.0, 1.0])
        else:
            axis = axis / axis_norm
        center = np.asarray(self.arc_center, dtype=float)
        # Build local basis: find two orthogonal vectors in the plane
        if abs(axis[2]) < 0.9:
            ref = np.array([0.0, 0.0, 1.0])
        else:
            ref = np.array([1.0, 0.0, 0.0])
        u = np.cross(axis, ref)
        u = u / np.linalg.norm(u)
        v = np.cross(axis, u)
        start_rad = math.radians(start_deg)
        sweep_rad = math.radians(sweep_deg)
        points = []
        for i in range(segs + 1):
            t = i / segs
            ang = start_rad + t * sweep_rad
            offset = radius * (math.cos(ang) * u + math.sin(ang) * v)
            points.append((center + offset).tolist())
        return points

    def _sweep_along_path(self, pts2d, path, parameters=None):
        """Sweep profile along path with local frame orientation and optional twist.
        Profile is assumed in local XY (normal +Z). Frame is built so local Z follows path tangent.
        """
        import math
        import numpy as np
        from .mesh import Mesh

        n = len(pts2d)
        if n < 3 or len(path) < 2:
            from .mesh import create_cube
            return create_cube(size=1.0, name=self.id)

        path = [np.asarray(p, dtype=float) for p in path]
        vertices = []
        faces = []
        total_twist = math.radians(self.resolved_twist(parameters))
        n_stations = len(path)

        # Initial up vector preference
        prev_up = np.array([0.0, 1.0, 0.0])

        for i, pos in enumerate(path):
            if i == 0:
                tangent = path[1] - path[0]
            elif i == n_stations - 1:
                tangent = path[-1] - path[-2]
            else:
                tangent = path[i + 1] - path[i - 1]
            t_norm = np.linalg.norm(tangent)
            if t_norm < 1e-8:
                tangent = np.array([0.0, 0.0, 1.0])
            else:
                tangent = tangent / t_norm

            # Build orthonormal frame: z = tangent, x/y from cross with preferred up
            up = prev_up - np.dot(prev_up, tangent) * tangent
            up_norm = np.linalg.norm(up)
            if up_norm < 1e-6:
                # Fallback
                if abs(tangent[2]) < 0.9:
                    up = np.array([0.0, 0.0, 1.0])
                else:
                    up = np.array([1.0, 0.0, 0.0])
                up = up - np.dot(up, tangent) * tangent
                up_norm = np.linalg.norm(up)
            up = up / up_norm
            right = np.cross(tangent, up)
            # Apply twist
            if abs(total_twist) > 1e-6 and n_stations > 1:
                twist_ang = total_twist * (i / (n_stations - 1))
                c, s = math.cos(twist_ang), math.sin(twist_ang)
                # Rotate right/up around tangent
                new_right = c * right + s * up
                new_up = -s * right + c * up
                right, up = new_right, new_up
            prev_up = up

            # Transform profile points: local (x,y,0) -> right*x + up*y + pos
            base = len(vertices)
            for x, y in pts2d:
                pt = pos + right * float(x) + up * float(y)
                vertices.append(pt.tolist())

            if i > 0:
                prev_base = base - n
                for j in range(n):
                    j2 = (j + 1) % n
                    a = prev_base + j
                    b = prev_base + j2
                    c = base + j2
                    d = base + j
                    faces.append([a, b, c])
                    faces.append([a, c, d])

        # Caps
        # Bottom
        for j in range(1, n - 1):
            faces.append([0, j + 1, j])
        # Top
        top = len(vertices) - n
        for j in range(1, n - 1):
            faces.append([top, top + j, top + j + 1])

        return Mesh(vertices=vertices, faces=faces, name=self.id)



class LoftFeature:
    """Loft between two or more sketch profiles using linear interpolation."""

    def __init__(self, sketch_ids: list, name: str = "Loft", sections: int = 1,
                 operation: str = "new", metadata=None, id: Optional[str] = None):
        self.id = id or _new_id("loft")
        self.type = "loft"
        self.name = name
        self.sketch_ids = list(sketch_ids)
        self.sections = sections
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "sketch_ids": self.sketch_ids,
            "sections": self.sections,
            "operation": self.operation,
        }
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
            operation=data.get("operation", "new"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def generate_mesh(self, sketches: list, parameters=None) -> Mesh:
        """Generate a lofted solid mesh by linearly interpolating profiles.

        sketches: ordered list of Sketch objects matching sketch_ids.
        Profiles are assumed planar in XY; simple linear blend in parameter space.
        """
        from .sketch import extract_simple_profiles
        from .mesh import Mesh, create_cube

        if len(sketches) < 2:
            return create_cube(size=1.0, name=self.id)

        # Extract first polygon from each sketch
        profiles = []
        for sk in sketches:
            projs = extract_simple_profiles(sk)
            poly = next((p for p in projs if p["type"] == "polygon" and p.get("points")), None)
            if poly is None:
                return create_cube(size=1.0, name=self.id)
            profiles.append(poly["points"])

        # For simplicity, resample all profiles to the same number of points (use the first)
        n = len(profiles[0])
        if n < 3:
            return create_cube(size=1.0, name=self.id)
        # Truncate or pad later profiles to n points (basic)
        aligned = [profiles[0]]
        for pts in profiles[1:]:
            if len(pts) >= n:
                aligned.append(pts[:n])
            else:
                # Repeat last point
                padded = list(pts) + [pts[-1]] * (n - len(pts))
                aligned.append(padded)

        # Generate intermediate stations by linear interpolation
        stations = []
        for i in range(len(aligned) - 1):
            a = aligned[i]
            b = aligned[i + 1]
            steps = max(1, self.sections)
            for s in range(steps + 1):
                if i > 0 and s == 0:
                    continue  # avoid duplicate
                t = s / steps
                station = []
                for j in range(n):
                    x = a[j][0] * (1 - t) + b[j][0] * t
                    y = a[j][1] * (1 - t) + b[j][1] * t
                    # Z: place sections along Z for visibility; simple stacking
                    z = float(i) + t
                    station.append([x, y, z])
                stations.append(station)

        if not stations:
            return create_cube(size=1.0, name=self.id)

        vertices = []
        faces = []
        for station in stations:
            base = len(vertices)
            vertices.extend(station)
            if base > 0:
                prev = base - n
                for j in range(n):
                    j2 = (j + 1) % n
                    a = prev + j
                    b = prev + j2
                    c = base + j2
                    d = base + j
                    faces.append([a, b, c])
                    faces.append([a, c, d])

        # Caps
        # Bottom
        for j in range(1, n - 1):
            faces.append([0, j + 1, j])
        # Top
        top = len(vertices) - n
        for j in range(1, n - 1):
            faces.append([top, top + j, top + j + 1])

        return Mesh(vertices=vertices, faces=faces, name=self.id)


class PatternFeature:
    """Linear or circular pattern of a source feature mesh."""

    def __init__(
        self,
        source_feature_id: str,
        pattern_type: str = "linear",
        count: int | str = 2,
        spacing: float | str = 10.0,
        direction=None,
        axis_point=None,
        axis_direction=None,
        angle: float | str = 360.0,
        name: str = "Pattern",
        operation: str = "new",
        metadata=None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("pattern")
        self.type = "pattern"
        self.name = name
        self.source_feature_id = source_feature_id
        self.pattern_type = pattern_type
        self.count = count
        self.spacing = spacing
        self.direction = direction or [1.0, 0.0, 0.0]
        self.axis_point = axis_point or [0.0, 0.0, 0.0]
        self.axis_direction = axis_direction or [0.0, 0.0, 1.0]
        self.angle = angle
        self.operation = operation
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "source_feature_id": self.source_feature_id,
            "pattern_type": self.pattern_type,
            "count": self.count,
            "spacing": self.spacing,
            "direction": self.direction,
            "axis_point": self.axis_point,
            "axis_direction": self.axis_direction,
            "angle": self.angle,
            "operation": self.operation,
        }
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
            pattern_type=data.get("pattern_type", "linear"),
            count=data.get("count", 2),
            spacing=data.get("spacing", 10.0),
            direction=data.get("direction"),
            axis_point=data.get("axis_point"),
            axis_direction=data.get("axis_direction"),
            angle=data.get("angle", 360.0),
            name=data.get("name", "Pattern"),
            operation=data.get("operation", "new"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def resolved_count(self, parameters=None) -> int:
        return max(2, int(_resolve_value(self.count, parameters, 2)))

    def resolved_spacing(self, parameters=None) -> float:
        return _resolve_value(self.spacing, parameters, 10.0)

    def resolved_angle(self, parameters=None) -> float:
        return _resolve_value(self.angle, parameters, 360.0)

    def generate_mesh(self, source_mesh: Mesh, parameters=None) -> Mesh:
        """Generate combined mesh of all pattern instances."""
        import numpy as np
        from .mesh import Mesh

        count = self.resolved_count(parameters)
        if count < 2 or source_mesh is None or not source_mesh.vertices:
            return source_mesh or Mesh(vertices=[], faces=[], name=self.id)

        all_verts = []
        all_faces = []
        src_verts = np.array(source_mesh.vertices, dtype=float)
        src_faces = source_mesh.faces or []

        if self.pattern_type == "linear":
            spacing = self.resolved_spacing(parameters)
            dir_vec = np.array(self.direction, dtype=float)
            norm = np.linalg.norm(dir_vec)
            if norm < 1e-8:
                dir_vec = np.array([1.0, 0.0, 0.0])
            else:
                dir_vec = dir_vec / norm
            for i in range(count):
                offset = dir_vec * (i * spacing)
                translated = src_verts + offset
                base = len(all_verts)
                all_verts.extend(translated.tolist())
                for face in src_faces:
                    all_faces.append([idx + base for idx in face])

        elif self.pattern_type == "circular":
            angle_deg = self.resolved_angle(parameters)
            step = angle_deg / count if count > 0 else 0.0
            axis_pt = np.array(self.axis_point, dtype=float)
            axis_dir = np.array(self.axis_direction, dtype=float)
            anorm = np.linalg.norm(axis_dir)
            if anorm < 1e-8:
                axis_dir = np.array([0.0, 0.0, 1.0])
            else:
                axis_dir = axis_dir / anorm
            for i in range(count):
                theta = np.deg2rad(i * step)
                # Rodrigues' rotation formula
                cos_t = np.cos(theta)
                sin_t = np.sin(theta)
                k = axis_dir
                # Rotate each vertex relative to axis_point
                rel = src_verts - axis_pt
                rotated = (
                    rel * cos_t
                    + np.cross(k, rel) * sin_t
                    + k * np.dot(rel, k)[:, None] * (1 - cos_t)
                )
                world = rotated + axis_pt
                base = len(all_verts)
                all_verts.extend(world.tolist())
                for face in src_faces:
                    all_faces.append([idx + base for idx in face])
        else:
            all_verts = src_verts.tolist()
            all_faces = src_faces

        return Mesh(vertices=all_verts, faces=all_faces, name=self.id)
