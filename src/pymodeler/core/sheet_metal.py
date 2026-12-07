"""Sheet metal rules, bend calculations, and flat-pattern generation.

Pure-Python implementation aligned with Fusion 360 / Onshape sheet-metal
concepts and the research notes in docs/research/sheet-metal.md.
All major data structures are validated against the JSON schemas in schemas/.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

try:
    import jsonschema
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    jsonschema = None  # type: ignore
    Draft202012Validator = None  # type: ignore

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"


class SheetMetalRuleValidationError(ValueError):
    """Raised when a sheet-metal rule or store fails schema validation."""


def _load_schema(name: str) -> dict:
    path = SCHEMA_DIR / name
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_sheet_metal_rule_data(data: dict) -> None:
    """Validate a rule-store dict against sheet_metal_rule.schema.json."""
    if jsonschema is None:
        return
    schema = _load_schema("sheet_metal_rule.schema.json")
    try:
        Draft202012Validator(schema).validate(data)
    except jsonschema.ValidationError as e:
        raise SheetMetalRuleValidationError(str(e)) from e


class SheetMetalRuleStore:
    """Validated library of sheet-metal rules."""

    def __init__(self, data: Optional[dict] = None, name: str = "Sheet Metal Rules") -> None:
        if data is None:
            data = {"name": name, "rules": []}
        validate_sheet_metal_rule_data(data)
        self.data = data

    @classmethod
    def from_rules(cls, rules: List[dict], name: str = "Sheet Metal Rules") -> "SheetMetalRuleStore":
        return cls({"name": name, "rules": rules})

    def add_rule(self, rule: dict) -> None:
        # Validate single rule by wrapping
        temp = {"rules": [rule]}
        validate_sheet_metal_rule_data(temp)
        self.data["rules"].append(rule)

    def get_rule(self, name: str) -> Optional[dict]:
        for r in self.data.get("rules", []):
            if r.get("name") == name:
                return r
        return None

    def to_dict(self) -> dict:
        return self.data


def create_default_sheet_metal_rules() -> SheetMetalRuleStore:
    """Starter rules for mild steel and aluminum."""
    rules = [
        {
            "name": "Mild Steel 1.5mm",
            "thickness": 1.5,
            "bend_radius": 1.5,
            "k_factor": 0.33,
            "relief_type": "rectangular",
            "unit": "mm",
        },
        {
            "name": "Aluminum 2.0mm",
            "thickness": 2.0,
            "bend_radius": 2.0,
            "k_factor": 0.40,
            "relief_type": "round",
            "unit": "mm",
        },
    ]
    return SheetMetalRuleStore.from_rules(rules)


def bend_allowance(thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    """Standard bend allowance: BA = (π/180) × angle × (R + K × T)."""
    if angle_deg == 0:
        return 0.0
    return (math.pi / 180.0) * abs(angle_deg) * (radius + k_factor * thickness)


def bend_deduction(thickness: float, radius: float, angle_deg: float, k_factor: float = 0.33) -> float:
    """Bend deduction: BD = 2 × (R + T) × tan(θ/2) − BA."""
    if angle_deg == 0:
        return 0.0
    theta_rad = math.radians(abs(angle_deg) / 2.0)
    ba = bend_allowance(thickness, radius, angle_deg, k_factor)
    return 2.0 * (radius + thickness) * math.tan(theta_rad) - ba


def compute_flat_length(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    radius: float,
    k_factor: float = 0.33,
) -> float:
    """Sum of straight flange lengths + bend allowances (tangent-to-tangent)."""
    total = sum(flange_lengths)
    for ang in bend_angles_deg:
        total += bend_allowance(thickness, radius, ang, k_factor)
    return total


def compute_flat_length_from_outside(
    outside_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    radius: float,
    k_factor: float = 0.33,
) -> float:
    """Subtract bend deductions from outside flange lengths."""
    total = sum(outside_lengths)
    for ang in bend_angles_deg:
        total -= bend_deduction(thickness, radius, ang, k_factor)
    return total


def generate_flat_pattern_polyline(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float = 1.0,
    radius: float = 1.0,
    k_factor: float = 0.33,
    samples_per_bend: int = 4,
) -> List[Tuple[float, float]]:
    """Simple linear-chain flat pattern as a single polyline (arc approximated)."""
    pts: List[Tuple[float, float]] = [(0.0, 0.0)]
    x, y = 0.0, 0.0
    heading = 0.0  # degrees
    n_bends = len(bend_angles_deg)
    for i, fl in enumerate(flange_lengths):
        # straight flange
        dx = fl * math.cos(math.radians(heading))
        dy = fl * math.sin(math.radians(heading))
        x += dx
        y += dy
        pts.append((x, y))
        if i < n_bends:
            ang = bend_angles_deg[i]
            ba = bend_allowance(thickness, radius, ang, k_factor)
            # sample arc
            r_neutral = radius + k_factor * thickness
            steps = max(samples_per_bend, 2)
            for s in range(1, steps + 1):
                frac = s / steps
                local_ang = ang * frac
                # approximate position along neutral axis
                arc_x = r_neutral * math.sin(math.radians(local_ang))
                arc_y = r_neutral * (1.0 - math.cos(math.radians(local_ang)))
                # rotate by current heading
                rx = arc_x * math.cos(math.radians(heading)) - arc_y * math.sin(math.radians(heading))
                ry = arc_x * math.sin(math.radians(heading)) + arc_y * math.cos(math.radians(heading))
                pts.append((x + rx, y + ry))
            heading += ang
            # advance position by the chord end of the arc
            end_ang = math.radians(ang)
            end_x = r_neutral * math.sin(end_ang)
            end_y = r_neutral * (1.0 - math.cos(end_ang))
            rx = end_x * math.cos(math.radians(heading - ang)) - end_y * math.sin(math.radians(heading - ang))
            ry = end_x * math.sin(math.radians(heading - ang)) + end_y * math.cos(math.radians(heading - ang))
            x += rx
            y += ry
            pts.append((x, y))
    return pts


def generate_flat_pattern_with_arcs(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float = 1.0,
    radius: float = 1.0,
    k_factor: float = 0.33,
    samples_per_bend: int = 8,
) -> dict:
    """Richer representation with separate polylines and arc metadata."""
    polylines: List[List[Tuple[float, float]]] = []
    arcs: List[dict] = []
    x, y = 0.0, 0.0
    heading = 0.0
    for i, fl in enumerate(flange_lengths):
        start = (x, y)
        dx = fl * math.cos(math.radians(heading))
        dy = fl * math.sin(math.radians(heading))
        x += dx
        y += dy
        end = (x, y)
        polylines.append([start, end])
        if i < len(bend_angles_deg):
            ang = bend_angles_deg[i]
            ba = bend_allowance(thickness, radius, ang, k_factor)
            r_n = radius + k_factor * thickness
            arc_pts = []
            steps = max(samples_per_bend, 2)
            for s in range(steps + 1):
                frac = s / steps
                local = ang * frac
                ax = r_n * math.sin(math.radians(local))
                ay = r_n * (1.0 - math.cos(math.radians(local)))
                rx = ax * math.cos(math.radians(heading)) - ay * math.sin(math.radians(heading))
                ry = ax * math.sin(math.radians(heading)) + ay * math.cos(math.radians(heading))
                arc_pts.append((x + rx, y + ry))
            polylines.append(arc_pts)
            arcs.append({
                "start": (x, y),
                "angle_deg": ang,
                "radius": r_n,
                "allowance": ba,
            })
            # update position to end of arc
            end_ang = math.radians(ang)
            end_ax = r_n * math.sin(end_ang)
            end_ay = r_n * (1.0 - math.cos(end_ang))
            rx = end_ax * math.cos(math.radians(heading)) - end_ay * math.sin(math.radians(heading))
            ry = end_ax * math.sin(math.radians(heading)) + end_ay * math.cos(math.radians(heading))
            x += rx
            y += ry
            heading += ang
    total = compute_flat_length(flange_lengths, bend_angles_deg, thickness, radius, k_factor)
    return {"polylines": polylines, "arcs": arcs, "total_length": total}


def generate_bend_table(
    thickness: float,
    radius: float,
    k_factor: float = 0.33,
    angles: Optional[Sequence[float]] = None,
) -> List[dict]:
    """BA/BD rows for common angles."""
    if angles is None:
        angles = [30, 45, 60, 90, 120, 135]
    rows = []
    for a in angles:
        rows.append({
            "angle_deg": a,
            "bend_allowance": bend_allowance(thickness, radius, a, k_factor),
            "bend_deduction": bend_deduction(thickness, radius, a, k_factor),
        })
    return rows


def generate_bend_table_for_rule(rule: dict, angles: Optional[Sequence[float]] = None) -> List[dict]:
    return generate_bend_table(
        rule["thickness"], rule["bend_radius"], rule.get("k_factor", 0.33), angles
    )


def bend_table_to_csv(rows: List[dict], rule_name: str = "") -> str:
    """Serialize bend table to CSV text."""
    lines = []
    if rule_name:
        lines.append(f"# Bend table for {rule_name}")
    lines.append("angle_deg,bend_allowance,bend_deduction")
    for r in rows:
        lines.append(f"{r['angle_deg']},{r['bend_allowance']:.6f},{r['bend_deduction']:.6f}")
    return "\n".join(lines) + "\n"


def export_flat_pattern_to_dxf(pattern: dict) -> str:
    """Minimal DXF text export of polylines (LWPOLYLINE entities)."""
    lines = [
        "0", "SECTION",
        "2", "HEADER",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "ENTITIES",
    ]
    for poly in pattern.get("polylines", []):
        if len(poly) < 2:
            continue
        lines.extend(["0", "LWPOLYLINE", "90", str(len(poly)), "70", "0"])
        for px, py in poly:
            lines.extend(["10", f"{px:.6f}", "20", f"{py:.6f}"])
    lines.extend(["0", "ENDSEC", "0", "EOF"])
    return "\n".join(lines) + "\n"


def generate_multi_body_flat_patterns(
    bodies: List[dict],
    thickness: float = 1.0,
    radius: float = 1.0,
    k_factor: float = 0.33,
    margin: float = 5.0,
) -> dict:
    """Unfold independent linear-chain bodies and stack them vertically."""
    patterns = []
    all_polys: List[List[Tuple[float, float]]] = []
    y_offset = 0.0
    total_length = 0.0
    for body in bodies:
        fl = body.get("flange_lengths", [])
        angs = body.get("bend_angles_deg", [])
        pat = generate_flat_pattern_with_arcs(fl, angs, thickness, radius, k_factor)
        # shift by y_offset
        shifted = []
        for poly in pat["polylines"]:
            shifted.append([(p[0], p[1] + y_offset) for p in poly])
        all_polys.extend(shifted)
        patterns.append(pat)
        total_length += pat["total_length"]
        # rough height estimate
        ys = [p[1] for poly in pat["polylines"] for p in poly]
        height = (max(ys) - min(ys)) if ys else 0.0
        y_offset += height + margin
    return {
        "patterns": patterns,
        "polylines": all_polys,
        "total_length": total_length,
        "margin": margin,
    }


def export_multi_body_flat_patterns_to_dxf(result: dict) -> str:
    return export_flat_pattern_to_dxf({"polylines": result.get("polylines", [])})


def _validate_tree(node: dict) -> None:
    if "length" not in node or node["length"] < 0:
        raise ValueError("Invalid tree node: length must be >= 0")
    for child in node.get("children", []):
        ang = child.get("bend_angle_deg")
        if ang is None or not (-180 <= ang <= 180):
            raise ValueError("bend_angle_deg must be in [-180, 180]")
        _validate_tree(child["node"])


def _make_notch(
    start: Tuple[float, float],
    heading_deg: float,
    width: float,
    depth: float,
    relief_type: str,
) -> List[Tuple[float, float]]:
    """Generate a closed notch polyline at the bend start."""
    if relief_type in ("tear", "none") or width <= 0 or depth <= 0:
        return []
    sx, sy = start
    h_rad = math.radians(heading_deg)
    # perpendicular (left/right)
    px = -math.sin(h_rad)
    py = math.cos(h_rad)
    # back along flange
    bx = -math.cos(h_rad)
    by = -math.sin(h_rad)
    hw = width / 2.0
    if relief_type in ("rectangular", "square"):
        p1 = (sx + px * hw, sy + py * hw)
        p2 = (p1[0] + bx * depth, p1[1] + by * depth)
        p3 = (sx - px * hw + bx * depth, sy - py * hw + by * depth)
        p4 = (sx - px * hw, sy - py * hw)
        return [p1, p2, p3, p4, p1]
    # round / obround: sampled semicircle
    pts = []
    steps = 12
    for i in range(steps + 1):
        frac = i / steps
        ang = math.pi * frac  # 0..π
        # offset along perpendicular then back
        ox = px * hw * math.cos(ang) + bx * depth * math.sin(ang)
        oy = py * hw * math.cos(ang) + by * depth * math.sin(ang)
        pts.append((sx + ox, sy + oy))
    pts.append(pts[0])  # close
    return pts


def generate_branched_flat_pattern(
    tree: dict,
    thickness: float = 1.0,
    radius: float = 1.0,
    k_factor: float = 0.33,
    samples_per_bend: int = 8,
    relief_width: float = 0.0,
    relief_depth: float = 0.0,
    relief_type: str = "rectangular",
) -> dict:
    """Generate flat pattern for a branched / tree-structured sheet-metal part.

    Returns dict with polylines, arcs, notches, total_length, and relief params.
    """
    _validate_tree(tree)
    polylines: List[List[Tuple[float, float]]] = []
    arcs: List[dict] = []
    notches: List[List[Tuple[float, float]]] = []
    total_length = 0.0

    def walk(node: dict, x: float, y: float, heading: float) -> None:
        nonlocal total_length
        fl = float(node["length"])
        total_length += fl
        start = (x, y)
        dx = fl * math.cos(math.radians(heading))
        dy = fl * math.sin(math.radians(heading))
        end_x = x + dx
        end_y = y + dy
        polylines.append([start, (end_x, end_y)])

        for child in node.get("children", []):
            ang = float(child["bend_angle_deg"])
            ba = bend_allowance(thickness, radius, ang, k_factor)
            total_length += ba
            r_n = radius + k_factor * thickness
            # arc samples
            arc_pts = []
            steps = max(samples_per_bend, 2)
            for s in range(steps + 1):
                frac = s / steps
                local = ang * frac
                ax = r_n * math.sin(math.radians(local))
                ay = r_n * (1.0 - math.cos(math.radians(local)))
                rx = ax * math.cos(math.radians(heading)) - ay * math.sin(math.radians(heading))
                ry = ax * math.sin(math.radians(heading)) + ay * math.cos(math.radians(heading))
                arc_pts.append((end_x + rx, end_y + ry))
            polylines.append(arc_pts)
            arcs.append({"start": (end_x, end_y), "angle_deg": ang, "radius": r_n, "allowance": ba})

            # notch at bend start
            if relief_width > 0 and relief_depth > 0:
                notch = _make_notch((end_x, end_y), heading, relief_width, relief_depth, relief_type)
                if notch:
                    notches.append(notch)
                    polylines.append(notch)

            # position and heading for child
            end_ang = math.radians(ang)
            end_ax = r_n * math.sin(end_ang)
            end_ay = r_n * (1.0 - math.cos(end_ang))
            crx = end_ax * math.cos(math.radians(heading)) - end_ay * math.sin(math.radians(heading))
            cry = end_ax * math.sin(math.radians(heading)) + end_ay * math.cos(math.radians(heading))
            child_x = end_x + crx
            child_y = end_y + cry
            child_heading = heading + ang
            walk(child["node"], child_x, child_y, child_heading)

    walk(tree, 0.0, 0.0, 0.0)

    return {
        "polylines": polylines,
        "arcs": arcs,
        "notches": notches,
        "total_length": total_length,
        "relief_width": relief_width,
        "relief_depth": relief_depth,
        "relief_type": relief_type,
    }


def export_branched_flat_pattern_to_dxf(pattern: dict) -> str:
    """DXF export including all polylines (flanges, arcs, notches)."""
    return export_flat_pattern_to_dxf(pattern)


__all__ = [
    "SheetMetalRuleStore",
    "SheetMetalRuleValidationError",
    "validate_sheet_metal_rule_data",
    "bend_allowance",
    "bend_deduction",
    "compute_flat_length",
    "compute_flat_length_from_outside",
    "generate_flat_pattern_polyline",
    "generate_flat_pattern_with_arcs",
    "generate_bend_table",
    "generate_bend_table_for_rule",
    "bend_table_to_csv",
    "create_default_sheet_metal_rules",
    "export_flat_pattern_to_dxf",
    "generate_multi_body_flat_patterns",
    "export_multi_body_flat_patterns_to_dxf",
    "generate_branched_flat_pattern",
    "export_branched_flat_pattern_to_dxf",
]
