"""Joinery rules for manufacturing helpers (Mozaik-inspired stub).

Defines a schema-validated store of construction methods (dado, dowel, screw, tenon, etc.)
and a simple suggestion helper that matches rules to parts by material category.
Validated against schemas/joinery_rule.schema.json.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from jsonschema import Draft202012Validator

from .material import MaterialStore
from .part import Part

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_JOINERY_SCHEMA_PATH = _SCHEMA_DIR / "joinery_rule.schema.json"

with open(_JOINERY_SCHEMA_PATH, encoding="utf-8") as f:
    JOINERY_SCHEMA = json.load(f)

_JOINERY_VALIDATOR = Draft202012Validator(JOINERY_SCHEMA)


class JoineryRuleValidationError(ValueError):
    """Raised when joinery rule data fails schema validation."""


def validate_joinery_rule_data(data: dict) -> None:
    """Validate a dict against the JoineryRuleStore JSON Schema."""
    errors = sorted(_JOINERY_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise JoineryRuleValidationError(
            "Joinery rule schema validation failed:\n" + "\n".join(messages)
        )


def _new_id(prefix: str = "join") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _normalize_rule(entry: dict) -> dict:
    """Ensure required defaults and id are present for a single rule dict."""
    r = dict(entry)
    if "id" not in r or not r["id"]:
        r["id"] = _new_id()
    r.setdefault("type", "other")
    return r


class JoineryRuleStore:
    """Schema-compliant library of joinery / construction rules."""

    def __init__(
        self,
        name: str = "Joinery Rules",
        rules: Optional[List[dict]] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("joinstore")
        self.name = name
        self.rules: List[dict] = [_normalize_rule(r) for r in (rules or [])]
        self.metadata = metadata or {}
        self.validate()

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "rules": list(self.rules),
        }
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_joinery_rule_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "JoineryRuleStore":
        validate_joinery_rule_data(data)
        return cls(
            name=data.get("name", "Joinery Rules"),
            rules=data.get("rules", []),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def names(self) -> List[str]:
        return [r["name"] for r in self.rules]

    def get(self, name_or_id: str) -> Optional[dict]:
        """Return the first rule matching name or id, or None."""
        for r in self.rules:
            if r.get("name") == name_or_id or r.get("id") == name_or_id:
                return r
        return None

    def add(
        self,
        name: str,
        type: str = "other",
        *,
        depth: Optional[float] = None,
        width_or_diameter: Optional[float] = None,
        spacing: Optional[float] = None,
        edge_offset: Optional[float] = None,
        material_categories: Optional[List[str]] = None,
        comment: Optional[str] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ) -> dict:
        """Add a joinery rule. Returns the created rule dict."""
        if any(r["name"] == name for r in self.rules):
            raise JoineryRuleValidationError(f"Joinery rule name already exists: {name}")
        entry: dict[str, Any] = {
            "id": id or _new_id(),
            "name": name,
            "type": type,
        }
        if depth is not None:
            entry["depth"] = float(depth)
        if width_or_diameter is not None:
            entry["width_or_diameter"] = float(width_or_diameter)
        if spacing is not None:
            entry["spacing"] = float(spacing)
        if edge_offset is not None:
            entry["edge_offset"] = float(edge_offset)
        if material_categories is not None:
            entry["material_categories"] = list(material_categories)
        if comment is not None:
            entry["comment"] = comment
        if metadata:
            entry["metadata"] = metadata
        entry = _normalize_rule(entry)
        self.rules.append(entry)
        self.validate()
        return entry

    def remove(self, name_or_id: str) -> bool:
        """Remove rule by name or id. Returns True if removed."""
        for i, r in enumerate(self.rules):
            if r.get("name") == name_or_id or r.get("id") == name_or_id:
                del self.rules[i]
                self.validate()
                return True
        return False

    def __len__(self) -> int:
        return len(self.rules)

    def __repr__(self) -> str:
        return f"<JoineryRuleStore id={self.id!r} name={self.name!r} count={len(self.rules)}>"


def create_default_joinery_rules() -> JoineryRuleStore:
    """Return a small starter library of common cabinet/furniture joinery rules."""
    store = JoineryRuleStore(name="Default Joinery Rules")
    store.add(
        "Standard Dado 6mm",
        type="dado",
        depth=6.0,
        width_or_diameter=6.0,
        material_categories=["wood", "composite"],
        comment="Common shelf dado in 18mm stock",
    )
    store.add(
        "Dowel 8mm @ 64mm",
        type="dowel",
        depth=12.0,
        width_or_diameter=8.0,
        spacing=64.0,
        edge_offset=32.0,
        material_categories=["wood"],
        comment="Typical dowel spacing for face frames / panels",
    )
    store.add(
        "Confirmat Screw 7mm",
        type="screw",
        depth=20.0,
        width_or_diameter=7.0,
        spacing=100.0,
        edge_offset=50.0,
        material_categories=["wood", "composite"],
        comment="Knock-down fastener common in frameless cabinets",
    )
    store.add(
        "Mortise & Tenon Stub",
        type="tenon",
        depth=15.0,
        width_or_diameter=8.0,
        material_categories=["wood"],
        comment="Simple tenon depth/width placeholder",
    )
    return store


def suggest_joinery(
    part_a: Part,
    part_b: Part,
    rule_store: Optional[JoineryRuleStore] = None,
    material_store: Optional[MaterialStore] = None,
) -> List[dict]:
    """Suggest applicable joinery rules for a pair of parts (stub).

    Matches rules whose material_categories overlap with either part's material
    category (resolved via MaterialStore when possible). Returns matching rule dicts.
    This is a lightweight helper; full geometric edge detection is future work.
    """
    if rule_store is None:
        rule_store = create_default_joinery_rules()

    def _category(part: Part) -> Optional[str]:
        mat = part.material
        if isinstance(mat, dict):
            return mat.get("category")
        if isinstance(mat, str) and material_store is not None:
            found = material_store.get(mat)
            if found:
                return found.get("category")
        return None

    cat_a = _category(part_a)
    cat_b = _category(part_b)
    categories = {c for c in (cat_a, cat_b) if c}

    suggestions = []
    for rule in rule_store.rules:
        preferred = set(rule.get("material_categories") or [])
        # Match if no preferred categories, or overlap, or no known part categories
        if not preferred or preferred.intersection(categories) or not categories:
            suggestions.append(dict(rule))
    return suggestions
