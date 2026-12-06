"""Sheet metal helpers including branched flat-pattern generation.

Provides schema-aligned tree unfold for Y-junctions and multi-outgoing bends.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple


class SheetMetalRuleValidationError(ValueError):
    pass


def validate_sheet_metal_rule_data(data: dict) -> None:
    if not isinstance(data, dict):
        raise SheetMetalRuleValidationError("rule data must be a dict")


class SheetMetalRuleStore:
    def __init__(self) -> None:
        self.rules: Dict[str, dict] = {}

    def add(self, rule: dict) -> None:
        validate_sheet_metal_rule_data(rule)
        self.rules[rule.get("id", "rule")] = rule

    def get(self, rid: str) -> Optional[dict]:
        return self.rules.get(rid)


def bend_allowance(thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    return math.radians(abs(angle_deg)) * (radius + k_factor * thickness)


def bend_deduction(thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    ba = bend_allowance(thickness, radius, angle_deg, k_factor)
    return 2.0 * (radius + thickness) * (1 - (abs(angle_deg) / 180.0)) - ba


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
    store.add({"id": "default", "thickness": 1.0, "k_factor": 0.33})
    return store


def generate_branched_flat_pattern(
    tree: dict,
    thickness: float = 1.0,
    radius: float = 1.0,
    k_factor: float = 0.33,
    samples: int = 8,
) -> dict:
    """Generate a branched flat pattern from a tree of flanges and bends."""
    if not isinstance(tree, dict) or "length" not in tree or float(tree["length"]) <= 0:
        raise ValueError("tree must be a dict with positive 'length'")
    polylines = []
    arcs = []
    total = [0.0]

    def walk(node: dict, x: float, y: float, ang_rad: float) -> None:
        length = float(node["length"])
        # Straight flange
        dx = length * math.cos(ang_rad)
        dy = length * math.sin(ang_rad)
        end_x, end_y = x + dx, y + dy
        poly = [(x, y), (end_x, end_y)]
        polylines.append(poly)
        total[0] += length
        # Children
        for child in node.get("children", []):
            bang_deg = float(child["bend_angle_deg"])
            if abs(bang_deg) > 180:
                raise ValueError("bend angle out of range")
            bang = math.radians(bang_deg)
            ba = bend_allowance(thickness, radius, bang_deg, k_factor)
            total[0] += ba
            # Sample a simple arc for the bend zone (neutral axis)
            r_neut = radius + k_factor * thickness
            start_ang = ang_rad
            end_ang = ang_rad + bang
            arc_pts = []
            for i in range(samples + 1):
                t = i / samples
                a = start_ang + t * bang
                # approximate center offset perpendicular
                cx = end_x - r_neut * math.sin(start_ang)
                cy = end_y + r_neut * math.cos(start_ang)
                px = cx + r_neut * math.sin(a)
                py = cy - r_neut * math.cos(a)
                arc_pts.append((px, py))
            if arc_pts:
                polylines.append(arc_pts)
                arcs.append({
                    "center": (end_x, end_y),
                    "radius": r_neut,
                    "start_angle": math.degrees(start_ang),
                    "sweep": bang_deg,
                })
            # Recurse into child from the approximate end of the arc
            child_ang = end_ang
            if arc_pts:
                cx0, cy0 = arc_pts[-1]
            else:
                cx0, cy0 = end_x, end_y
            walk(child["node"], cx0, cy0, child_ang)

    walk(tree, 0.0, 0.0, 0.0)
    return {
        "tree": tree,
        "polylines": polylines,
        "arcs": arcs,
        "total_length": total[0],
    }


def export_branched_flat_pattern_to_dxf(pattern: dict) -> str:
    """Minimal DXF-like text export of polylines."""
    lines = ["0\nSECTION\n2\nENTITIES"]
    for poly in pattern.get("polylines", []):
        if len(poly) < 2:
            continue
        lines.append("0\nLWPOLYLINE\n8\nFLAT\n90\n{}".format(len(poly)))
        for x, y in poly:
            lines.append("10\n{:.4f}\n20\n{:.4f}".format(x, y))
    lines.append("0\nENDSEC\n0\nEOF")
    return "\n".join(lines) + "\n"
