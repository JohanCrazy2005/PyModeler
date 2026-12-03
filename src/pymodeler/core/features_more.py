"""Additional parametric features: Fillet, Chamfer, Sweep, Loft, Pattern, FeatureHistory.

Minimal functional stubs sufficient for import, serialization, and basic history.
Full mesh generation is improved incrementally; these produce simple placeholder meshes
or delegate where possible so the application remains runnable.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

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
        # Minimal: a long box standing in for the swept solid
        return create_cube(size=2.0)


class LoftFeature(_BaseFeature):
    feature_type = "loft"

    def generate_mesh(self, context: Optional[Dict] = None) -> Optional[Mesh]:
        return create_cube(size=1.5)


class PatternFeature(_BaseFeature):
    feature_type = "pattern"

    def generate_mesh(self, context: Optional[Dict] = None) -> Optional[Mesh]:
        return create_cube(size=1.0)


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
        hist = cls(name=data.get("name", "Feature History"), id=data.get("id"))
        hist.rollback_marker = data.get("rollback_marker")
        # Features are stored as dicts; real reconstruction happens higher up when types are known
        hist.features = data.get("features", [])
        return hist

    def recompute_meshes(self, context: Optional[Dict] = None) -> List[Mesh]:
        meshes = []
        for feat in self.active_features():
            if hasattr(feat, "generate_mesh"):
                m = feat.generate_mesh(context)
                if m is not None:
                    meshes.append(m)
        return meshes
