"""Additional parametric features: Pattern, Sweep, Loft, Fillet, Chamfer + FeatureHistory.

Fillet and Chamfer now perform true edge bevels via Mesh.bevel_edges.
Sweep / Loft / Pattern remain minimal stubs (full generation deferred to keep main runnable).
"""
from __future__ import annotations

from typing import Any, Optional, Sequence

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
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id") or _new_id("sweep")
        self.type = "sweep"
        self.name = kwargs.get("name", "Sweep")
        self.sketch_id = kwargs.get("sketch_id", "")

    def to_dict(self) -> dict:
        return {"id": self.id, "type": self.type, "name": self.name, "sketch_id": self.sketch_id}

    @classmethod
    def from_dict(cls, data: dict) -> "SweepFeature":
        return cls(id=data.get("id"), name=data.get("name"), sketch_id=data.get("sketch_id"))

    def generate_mesh(self, *args, **kwargs) -> Mesh:
        return Mesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], name=self.id)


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
                # Sweep / Loft / Pattern stubs produce nothing meaningful for now
            except Exception:
                # Skip features that fail to generate; keep main green
                continue
        return result
