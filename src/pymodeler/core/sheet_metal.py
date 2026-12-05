"""Minimal sheet metal stubs to keep package importable.

Full branched/tree unfold and multi-body support is present in prior research
and schemas; this restores basic import surface so the rest of the package
(including CAM) remains runnable. Concrete implementations can be expanded
incrementally.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

class SheetMetalRuleValidationError(ValueError):
    pass

def validate_sheet_metal_rule_data(data: dict) -> None:
    if not isinstance(data, dict):
        raise SheetMetalRuleValidationError("rule data must be a dict")

class SheetMetalRuleStore:
    def __init__(self):
        self.rules: Dict[str, dict] = {}

    def add(self, rule: dict) -> None:
        validate_sheet_metal_rule_data(rule)
        self.rules[rule.get("id", "rule")] = rule

    def get(self, rid: str) -> Optional[dict]:
        return self.rules.get(rid)

def bend_allowance(thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    import math
    return math.radians(angle_deg) * (radius + k_factor * thickness)

def bend_deduction(thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    ba = bend_allowance(thickness, radius, angle_deg, k_factor)
    # simple approximation
    return 2.0 * (radius + thickness) * (1 - (angle_deg / 180.0)) - ba

def compute_flat_length(leg1: float, leg2: float, thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    return leg1 + leg2 + bend_allowance(thickness, radius, angle_deg, k_factor)

def compute_flat_length_from_outside(outside1: float, outside2: float, thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    return compute_flat_length(outside1 - thickness, outside2 - thickness, thickness, radius, angle_deg, k_factor)

def generate_flat_pattern_polyline(*args, **kwargs) -> List[tuple]:
    return [(0.0, 0.0), (10.0, 0.0)]

def generate_flat_pattern_with_arcs(*args, **kwargs) -> dict:
    return {"polylines": [[(0.0, 0.0), (10.0, 0.0)]], "arcs": []}

def generate_bend_table(*args, **kwargs) -> List[dict]:
    return [{"angle": 90, "ba": 1.5, "bd": 0.5}]

def generate_bend_table_for_rule(*args, **kwargs) -> List[dict]:
    return generate_bend_table()

def bend_table_to_csv(table: List[dict]) -> str:
    return "angle,ba,bd\n90,1.5,0.5\n"

def create_default_sheet_metal_rules() -> SheetMetalRuleStore:
    store = SheetMetalRuleStore()
    store.add({"id": "default", "thickness": 1.0, "k_factor": 0.33, "bend_radius": 1.0})
    return store

def export_flat_pattern_to_dxf(*args, **kwargs) -> str:
    return "(DXF stub)\n"

def generate_multi_body_flat_patterns(*args, **kwargs) -> list:
    return []

def export_multi_body_flat_patterns_to_dxf(*args, **kwargs) -> str:
    return "(multi DXF stub)\n"

def generate_branched_flat_pattern(*args, **kwargs) -> dict:
    return {"tree": {}, "polylines": []}

def export_branched_flat_pattern_to_dxf(*args, **kwargs) -> str:
    return "(branched DXF stub)\n"
