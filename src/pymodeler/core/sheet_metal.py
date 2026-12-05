"""Sheet-metal rules, bend allowance, and basic flat-pattern helpers.

Pure-Python implementation aligned with Fusion / Onshape / Mozaik concepts.
All major data validated against schemas/sheet_metal_rule.schema.json.
"""

from __future__ import annotations

import json
import math
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import jsonschema
from jsonschema import Draft202012Validator

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_SHEET_METAL_SCHEMA_PATH = _SCHEMA_DIR / "sheet_metal_rule.schema.json"

with open(_SHEET_METAL_SCHEMA_PATH, encoding="utf-8") as f:
    SHEET_METAL_SCHEMA = json.load(f)

_SHEET_METAL_VALIDATOR = Draft202012Validator(SHEET_METAL_SCHEMA)


class SheetMetalRuleValidationError(ValueError):
    """Raised when sheet-metal rule data fails schema validation."""


def validate_sheet_metal_rule_data(data: dict) -> None:
    """Validate a dict against the SheetMetalRuleStore JSON Schema."""
    errors = sorted(_SHEET_METAL_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise SheetMetalRuleValidationError(
            "Sheet metal rule schema validation failed:\n" + "\n".join(messages)
        )


def bend_allowance(
    thickness: float,
    bend_radius: float,
    k_factor: float,
    angle_deg: float,
) -> float:
    """Standard bend allowance: BA = (π/180) * angle * (R + K * T).

    Angle is the bend angle (degrees, 0–180 typical).
    Returns the length of the neutral-axis arc.
    """
    if thickness <= 0:
        raise ValueError("thickness must be positive")
    if bend_radius < 0:
        raise ValueError("bend_radius must be non-negative")
    if not (0 <= k_factor <= 0.5):
        raise ValueError("k_factor must be in [0, 0.5]")
    if angle_deg < 0:
        raise ValueError("angle_deg must be non-negative")
    if angle_deg == 0:
        return 0.0
    return (math.pi / 180.0) * angle_deg * (bend_radius + k_factor * thickness)


def bend_deduction(
    thickness: float,
    bend_radius: float,
    k_factor: float,
    angle_deg: float,
) -> float:
    """Bend deduction (outside-to-outside): BD = 2 * (R + T) * tan(θ/2) - BA.

    Useful when flange lengths are given as outside dimensions.
    """
    ba = bend_allowance(thickness, bend_radius, k_factor, angle_deg)
    half = math.radians(angle_deg / 2.0)
    outside_setback = (bend_radius + thickness) * math.tan(half)
    return 2.0 * outside_setback - ba


def compute_flat_length(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float,
) -> Dict[str, Any]:
    """Minimal linear-chain flat length (tangent-to-tangent flange lengths + BAs).

    flange_lengths: straight lengths between bend tangent points.
    bend_angles_deg: one per bend (len == len(flanges) - 1).
    """
    if not flange_lengths:
        raise ValueError("at least one flange length required")
    if any(fl < 0 for fl in flange_lengths):
        raise ValueError("flange lengths must be non-negative")
    if len(bend_angles_deg) != len(flange_lengths) - 1:
        raise ValueError("bend angles count must be flange count - 1")

    bas = [
        bend_allowance(thickness, bend_radius, k_factor, ang)
        for ang in bend_angles_deg
    ]
    total = sum(flange_lengths) + sum(bas)
    return {
        "total_length": total,
        "flange_lengths": list(flange_lengths),
        "bend_allowances": bas,
        "bend_angles_deg": list(bend_angles_deg),
    }


def compute_flat_length_from_outside(
    outside_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float,
) -> Dict[str, Any]:
    """Flat length when given outside flange dimensions (common shop practice).

    Subtracts bend deductions for each bend.
    """
    if not outside_lengths:
        raise ValueError("at least one outside length required")
    if any(ol < 0 for ol in outside_lengths):
        raise ValueError("outside lengths must be non-negative")
    if len(bend_angles_deg) != len(outside_lengths) - 1:
        raise ValueError("bend angles count must be outside length count - 1")

    bds = [
        bend_deduction(thickness, bend_radius, k_factor, ang)
        for ang in bend_angles_deg
    ]
    total = sum(outside_lengths) - sum(bds)
    return {
        "total_length": total,
        "outside_lengths": list(outside_lengths),
        "bend_deductions": bds,
        "bend_angles_deg": list(bend_angles_deg),
    }


def generate_flat_pattern_polyline(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float,
    start_x: float = 0.0,
    start_y: float = 0.0,
    start_angle_deg: float = 0.0,
) -> Dict[str, Any]:
    """Simple 2D polyline of a linear chain (flanges + bend zones).

    Returns ordered points and segment annotations (straight / bend).
    Bend zones are represented as short arcs approximated by the BA length
    along the current direction (linear approximation for early visualization).
    """
    result = compute_flat_length(
        flange_lengths, bend_angles_deg, thickness, bend_radius, k_factor
    )
    points: List[Tuple[float, float]] = [(start_x, start_y)]
    segments: List[dict] = []
    x, y = start_x, start_y
    heading = math.radians(start_angle_deg)

    for i, fl in enumerate(flange_lengths):
        # straight flange
        dx = fl * math.cos(heading)
        dy = fl * math.sin(heading)
        x += dx
        y += dy
        points.append((x, y))
        segments.append({"type": "flange", "index": i, "length": fl, "end": (x, y)})

        if i < len(bend_angles_deg):
            ba = result["bend_allowances"][i]
            ang = math.radians(bend_angles_deg[i])
            # approximate bend zone as straight of length BA in current heading
            # then rotate heading by the bend angle (positive = left / CCW)
            dx = ba * math.cos(heading)
            dy = ba * math.sin(heading)
            x += dx
            y += dy
            points.append((x, y))
            segments.append({
                "type": "bend",
                "index": i,
                "length": ba,
                "angle_deg": bend_angles_deg[i],
                "end": (x, y),
            })
            heading += ang

    return {
        "points": points,
        "segments": segments,
        "total_length": result["total_length"],
        "bend_allowances": result["bend_allowances"],
    }


def generate_flat_pattern_with_arcs(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float,
    start_x: float = 0.0,
    start_y: float = 0.0,
    start_angle_deg: float = 0.0,
    arc_samples: int = 8,
    relief_size: float = 0.0,
) -> Dict[str, Any]:
    """Richer 2D flat pattern with true circular-arc sampling of bend zones.

    Neutral-axis radius = bend_radius + k_factor * thickness.
    Each bend is sampled as an arc of that radius subtending the bend angle,
    with arc length exactly equal to the bend allowance.
    Optional rectangular relief notches of size relief_size are inserted at
    the start of each bend zone (simple multi-flange visualization aid).

    Returns ordered points, segment annotations, and arc metadata.
    """
    if arc_samples < 2:
        raise ValueError("arc_samples must be >= 2")
    result = compute_flat_length(
        flange_lengths, bend_angles_deg, thickness, bend_radius, k_factor
    )
    neutral_radius = bend_radius + k_factor * thickness
    points: List[Tuple[float, float]] = [(start_x, start_y)]
    segments: List[dict] = []
    arcs: List[dict] = []
    x, y = start_x, start_y
    heading = math.radians(start_angle_deg)

    for i, fl in enumerate(flange_lengths):
        # straight flange
        dx = fl * math.cos(heading)
        dy = fl * math.sin(heading)
        x += dx
        y += dy
        points.append((x, y))
        segments.append({"type": "flange", "index": i, "length": fl, "end": (x, y)})

        if i < len(bend_angles_deg):
            ba = result["bend_allowances"][i]
            ang_rad = math.radians(bend_angles_deg[i])
            # optional simple rectangular relief notch at bend start
            if relief_size > 0:
                # notch perpendicular to heading (positive left)
                nx = x + relief_size * math.cos(heading + math.pi / 2)
                ny = y + relief_size * math.sin(heading + math.pi / 2)
                points.append((nx, ny))
                points.append((x, y))  # return to path
                segments.append({
                    "type": "relief",
                    "index": i,
                    "size": relief_size,
                    "end": (x, y),
                })

            # true arc sampling: center is offset by neutral_radius perpendicular
            # to current heading (positive bend = CCW, center to the left)
            center_x = x + neutral_radius * math.cos(heading + math.pi / 2)
            center_y = y + neutral_radius * math.sin(heading + math.pi / 2)
            start_ang = heading - math.pi / 2  # tangent continuity
            arc_points: List[Tuple[float, float]] = []
            for s in range(1, arc_samples + 1):
                t = s / arc_samples
                a = start_ang + t * ang_rad
                px = center_x + neutral_radius * math.cos(a)
                py = center_y + neutral_radius * math.sin(a)
                arc_points.append((px, py))
                points.append((px, py))
            x, y = points[-1]
            segments.append({
                "type": "bend",
                "index": i,
                "length": ba,
                "angle_deg": bend_angles_deg[i],
                "end": (x, y),
                "arc_samples": arc_samples,
                "neutral_radius": neutral_radius,
            })
            arcs.append({
                "index": i,
                "center": (center_x, center_y),
                "radius": neutral_radius,
                "start_angle": start_ang,
                "sweep": ang_rad,
                "points": arc_points,
            })
            heading += ang_rad

    return {
        "points": points,
        "segments": segments,
        "arcs": arcs,
        "total_length": result["total_length"],
        "bend_allowances": result["bend_allowances"],
        "neutral_radius": neutral_radius,
    }


class SheetMetalRuleStore:
    """Schema-validated library of sheet-metal rules."""

    def __init__(self, name: str = "Sheet Metal Rules", store_id: Optional[str] = None):
        self.id = store_id or str(uuid.uuid4())
        self.name = name
        self.rules: List[dict] = []

    def __len__(self) -> int:
        return len(self.rules)

    def validate(self) -> None:
        validate_sheet_metal_rule_data(self.to_dict())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "rules": [dict(r) for r in self.rules],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SheetMetalRuleStore":
        validate_sheet_metal_rule_data(data)
        store = cls(name=data.get("name", "Sheet Metal Rules"), store_id=data.get("id"))
        store.rules = [dict(r) for r in data.get("rules", [])]
        return store

    def add(
        self,
        name: str,
        thickness: float,
        bend_radius: float,
        k_factor: float,
        relief_type: str = "rectangular",
        unit: str = "mm",
        comment: str = "",
        rule_id: Optional[str] = None,
    ) -> dict:
        if self.get(name) is not None:
            raise SheetMetalRuleValidationError(f"Rule name '{name}' already exists")
        rule = {
            "id": rule_id or str(uuid.uuid4()),
            "name": name,
            "thickness": float(thickness),
            "bend_radius": float(bend_radius),
            "k_factor": float(k_factor),
            "relief_type": relief_type,
            "unit": unit,
            "comment": comment,
        }
        self.rules.append(rule)
        self.validate()
        return rule

    def get(self, name_or_id: str) -> Optional[dict]:
        for r in self.rules:
            if r.get("name") == name_or_id or r.get("id") == name_or_id:
                return r
        return None

    def remove(self, name_or_id: str) -> bool:
        before = len(self.rules)
        self.rules = [
            r for r in self.rules
            if r.get("name") != name_or_id and r.get("id") != name_or_id
        ]
        if len(self.rules) < before:
            self.validate()
            return True
        return False

    def names(self) -> List[str]:
        return [r["name"] for r in self.rules]


def create_default_sheet_metal_rules() -> SheetMetalRuleStore:
    """Starter library with common mild-steel and aluminum rules."""
    store = SheetMetalRuleStore(name="Default Sheet Metal Rules")
    store.add(
        "Mild Steel 1.5mm",
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.40,
        relief_type="rectangular",
        unit="mm",
        comment="Common air-bend starting point",
    )
    store.add(
        "Mild Steel 2.0mm",
        thickness=2.0,
        bend_radius=2.0,
        k_factor=0.40,
        relief_type="rectangular",
        unit="mm",
    )
    store.add(
        "Aluminum 1.5mm",
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.38,
        relief_type="rectangular",
        unit="mm",
        comment="Softer alloy, slightly lower K",
    )
    return store


def generate_bend_table(
    thickness: float,
    bend_radius: float,
    k_factor: float,
    angles_deg: Optional[Sequence[float]] = None,
) -> List[Dict[str, float]]:
    """Generate a bend table (BA / BD) for a set of common angles.

    Default angles: 30, 45, 60, 90, 120, 135 degrees.
    Returns list of dicts suitable for CSV export or shop reference.
    """
    if angles_deg is None:
        angles_deg = (30.0, 45.0, 60.0, 90.0, 120.0, 135.0)
    if thickness <= 0:
        raise ValueError("thickness must be positive")
    if bend_radius < 0:
        raise ValueError("bend_radius must be non-negative")
    if not (0 <= k_factor <= 0.5):
        raise ValueError("k_factor must be in [0, 0.5]")

    neutral_radius = bend_radius + k_factor * thickness
    rows: List[Dict[str, float]] = []
    for ang in angles_deg:
        if ang < 0:
            raise ValueError("angles must be non-negative")
        ba = bend_allowance(thickness, bend_radius, k_factor, ang)
        bd = bend_deduction(thickness, bend_radius, k_factor, ang)
        rows.append({
            "angle_deg": float(ang),
            "bend_allowance": ba,
            "bend_deduction": bd,
            "neutral_radius": neutral_radius,
        })
    return rows


def bend_table_to_csv(
    rows: Sequence[Dict[str, float]],
    path: Optional[Path] = None,
    rule_name: str = "",
) -> str:
    """Serialize a bend table to CSV text (and optionally write to path).

    Columns: angle_deg, bend_allowance, bend_deduction, neutral_radius.
    """
    import csv
    import io

    fieldnames = ["angle_deg", "bend_allowance", "bend_deduction", "neutral_radius"]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in fieldnames})
    text = buf.getvalue()
    if rule_name:
        text = f"# Bend table for {rule_name}\n" + text
    if path is not None:
        path.write_text(text, encoding="utf-8")
    return text


def generate_bend_table_for_rule(
    rule: dict,
    angles_deg: Optional[Sequence[float]] = None,
) -> List[Dict[str, float]]:
    """Convenience wrapper using a rule dict from SheetMetalRuleStore."""
    return generate_bend_table(
        thickness=float(rule["thickness"]),
        bend_radius=float(rule["bend_radius"]),
        k_factor=float(rule["k_factor"]),
        angles_deg=angles_deg,
    )


def export_flat_pattern_to_dxf(
    flat_pattern: Dict[str, Any],
    path: Path,
    layer: str = "FLAT_PATTERN",
    use_arcs: bool = True,
) -> None:
    """Export a generated flat pattern (from generate_flat_pattern_*) to DXF.

    Uses ezdxf. Prefers true ARC entities when arc metadata is present and
    use_arcs=True; otherwise falls back to LWPOLYLINE of the sampled points.
    Creates a simple DXF document with one layer.
    """
    try:
        import ezdxf
    except ImportError as exc:
        raise RuntimeError("ezdxf is required for DXF export") from exc

    if "points" not in flat_pattern:
        raise ValueError("flat_pattern must contain 'points'")

    doc = ezdxf.new(dxfversion="R2010")
    msp = doc.modelspace()
    if layer not in doc.layers:
        doc.layers.add(layer, color=7)

    points = flat_pattern["points"]
    if len(points) < 2:
        raise ValueError("flat pattern must have at least two points")

    # Prefer true arcs when available
    if use_arcs and flat_pattern.get("arcs"):
        # Draw flanges as lines and bends as arcs
        # Walk segments and emit appropriate entities
        # For simplicity and robustness: emit the full polyline, then overlay arcs if desired.
        # Here we emit LWPOLYLINE for the whole chain (always valid) and
        # additional ARC entities for each bend when metadata allows.
        msp.add_lwpolyline(
            points,
            dxfattribs={"layer": layer, "closed": False},
        )
        for arc_meta in flat_pattern["arcs"]:
            cx, cy = arc_meta["center"]
            radius = float(arc_meta["radius"])
            start_ang = math.degrees(arc_meta["start_angle"])
            end_ang = start_ang + math.degrees(arc_meta["sweep"])
            msp.add_arc(
                center=(cx, cy),
                radius=radius,
                start_angle=start_ang,
                end_angle=end_ang,
                dxfattribs={"layer": layer},
            )
    else:
        msp.add_lwpolyline(
            points,
            dxfattribs={"layer": layer, "closed": False},
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(str(path))



def _bounding_box(points: Sequence[Tuple[float, float]]) -> Tuple[float, float, float, float]:
    """Return (min_x, min_y, max_x, max_y) for a list of 2D points."""
    if not points:
        return (0.0, 0.0, 0.0, 0.0)
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


def generate_multi_body_flat_patterns(
    bodies: Sequence[Dict[str, Any]],
    thickness: float,
    bend_radius: float,
    k_factor: float,
    margin: float = 5.0,
    arc_samples: int = 8,
    relief_size: float = 0.0,
    use_arcs: bool = True,
) -> Dict[str, Any]:
    """Generate independent flat patterns for multiple sheet-metal bodies.

    Each body is a linear chain described by:
      - flange_lengths: Sequence[float]
      - bend_angles_deg: Sequence[float]
      - optional start_angle_deg, name

    Bodies are laid out vertically (increasing Y) with the given margin so they
    do not overlap, suitable for visualization or combined DXF export.
    This is a refinement beyond single linear chains (multi-body support).

    Returns a dict with:
      - patterns: list of individual flat-pattern results (each shifted)
      - combined_points: all points after layout (for simple preview)
      - total_length: sum of individual flat lengths
      - layout: list of {name, origin, bbox, total_length}
    """
    if not bodies:
        raise ValueError("at least one body required")

    patterns: List[Dict[str, Any]] = []
    layout_info: List[Dict[str, Any]] = []
    combined_points: List[Tuple[float, float]] = []
    current_y = 0.0
    total_length = 0.0

    for idx, body in enumerate(bodies):
        flange_lengths = body.get("flange_lengths", [])
        bend_angles = body.get("bend_angles_deg", [])
        start_angle = float(body.get("start_angle_deg", 0.0))
        name = body.get("name", f"body_{idx}")

        if use_arcs:
            pat = generate_flat_pattern_with_arcs(
                flange_lengths=flange_lengths,
                bend_angles_deg=bend_angles,
                thickness=thickness,
                bend_radius=bend_radius,
                k_factor=k_factor,
                start_x=0.0,
                start_y=0.0,
                start_angle_deg=start_angle,
                arc_samples=arc_samples,
                relief_size=relief_size,
            )
        else:
            pat = generate_flat_pattern_polyline(
                flange_lengths=flange_lengths,
                bend_angles_deg=bend_angles,
                thickness=thickness,
                bend_radius=bend_radius,
                k_factor=k_factor,
                start_x=0.0,
                start_y=0.0,
                start_angle_deg=start_angle,
            )

        # Compute bbox of this pattern (unshifted)
        min_x, min_y, max_x, max_y = _bounding_box(pat["points"])
        height = max_y - min_y
        width = max_x - min_x

        # Shift so that min_y becomes current_y (and min_x stays relative)
        shift_y = current_y - min_y
        shifted_points = [(px, py + shift_y) for px, py in pat["points"]]
        pat["points"] = shifted_points
        # Also shift arc centers if present
        if "arcs" in pat:
            for arc in pat["arcs"]:
                cx, cy = arc["center"]
                arc["center"] = (cx, cy + shift_y)
                arc["points"] = [(px, py + shift_y) for px, py in arc["points"]]

        patterns.append(pat)
        combined_points.extend(shifted_points)
        total_length += pat["total_length"]

        layout_info.append({
            "name": name,
            "origin": (0.0, current_y),
            "bbox": (min_x, current_y, max_x, current_y + height),
            "width": width,
            "height": height,
            "total_length": pat["total_length"],
        })

        # Advance for next body
        current_y += height + margin

    return {
        "patterns": patterns,
        "combined_points": combined_points,
        "total_length": total_length,
        "layout": layout_info,
        "body_count": len(bodies),
        "margin": margin,
    }


def export_multi_body_flat_patterns_to_dxf(
    multi_result: Dict[str, Any],
    path: Path,
    layer: str = "FLAT_PATTERNS",
    use_arcs: bool = True,
) -> None:
    """Export all bodies from a multi-body result into a single DXF file.

    Each body is placed on the same layer with its laid-out coordinates.
    """
    try:
        import ezdxf
    except ImportError as exc:
        raise RuntimeError("ezdxf is required for DXF export") from exc

    patterns = multi_result.get("patterns", [])
    if not patterns:
        raise ValueError("no patterns to export")

    doc = ezdxf.new(dxfversion="R2010")
    msp = doc.modelspace()
    if layer not in doc.layers:
        doc.layers.add(layer, color=7)

    for pat in patterns:
        points = pat.get("points", [])
        if len(points) < 2:
            continue
        msp.add_lwpolyline(
            points,
            dxfattribs={"layer": layer, "closed": False},
        )
        if use_arcs and pat.get("arcs"):
            for arc_meta in pat["arcs"]:
                cx, cy = arc_meta["center"]
                radius = float(arc_meta["radius"])
                start_ang = math.degrees(arc_meta["start_angle"])
                end_ang = start_ang + math.degrees(arc_meta["sweep"])
                msp.add_arc(
                    center=(cx, cy),
                    radius=radius,
                    start_angle=start_ang,
                    end_angle=end_ang,
                    dxfattribs={"layer": layer},
                )

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(str(path))
