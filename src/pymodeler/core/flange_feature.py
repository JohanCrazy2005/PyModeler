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


__all__ = ["BaseFlangeFeature", "validate_flange_data"]
