"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Pure-Python 2.5D pocket/contour generation with multiple strategies,
lead-ins, corner radii, cutter compensation, rest-machining, and G-code export.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

try:
    import jsonschema
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    jsonschema = None  # type: ignore
    Draft202012Validator = None  # type: ignore

from .mesh import Mesh

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"


class ToolpathValidationError(ValueError):
    """Raised when toolpath data fails schema or geometric validation."""


def _load_schema(name: str) -> dict:
    path = SCHEMA_DIR / name
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_toolpath_data(data: dict) -> None:
    if jsonschema is None:
        return
    schema = _load_schema("toolpath.schema.json")
    try:
        Draft202012Validator(schema).validate(data)
    except jsonschema.ValidationError as e:
        raise ToolpathValidationError(str(e)) from e


def validate_multi_setup_data(data: dict) -> None:
    if jsonschema is None:
        return
    schema = _load_schema("multi_setup.schema.json")
    try:
        Draft202012Validator(schema).validate(data)
    except jsonschema.ValidationError as e:
        raise ToolpathValidationError(str(e)) from e


def _fmt(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".") if v != 0 else "0"


def compute_rest_residuals(
    width: float,
    height: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> dict:
    """Estimate residual corner material left by a larger previous tool."""
    if previous_tool_diameter <= 0 or previous_tool_diameter <= current_tool_diameter:
        return {
            "residual_area": 0.0,
            "regions": [],
            "corner_side": 0.0,
            "notes": "No residual",
        }
    r = previous_tool_diameter / 2.0
    corner_side = r
    residual_area = 4 * (r ** 2) * (1 - math.pi / 4)
    regions = [
        {"name": "bottom-left", "x": 0, "y": 0, "side": corner_side},
        {"name": "bottom-right", "x": width - corner_side, "y": 0, "side": corner_side},
        {"name": "top-left", "x": 0, "y": height - corner_side, "side": corner_side},
        {"name": "top-right", "x": width - corner_side, "y": height - corner_side, "side": corner_side},
    ]
    return {
        "residual_area": residual_area,
        "regions": regions,
        "corner_side": corner_side,
        "notes": f"Ø{previous_tool_diameter:.2f} previous tool residual corners",
    }


def compute_residual_mesh(
    width: float,
    height: float,
    depth: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> dict:
    """Produce a simple mesh of residual corner prisms."""
    info = compute_rest_residuals(width, height, previous_tool_diameter, current_tool_diameter)
    if info["residual_area"] == 0:
        return {"mesh": None, "method": "none", "residual_area": 0.0, "notes": "No residual", "volume_estimate": 0.0}
    side = info["corner_side"]
    verts: List[List[float]] = []
    faces: List[List[int]] = []
    base = 0
    for region in info["regions"]:
        x0, y0 = region["x"], region["y"]
        # box 8 verts
        box = [
            [x0, y0, 0],
            [x0 + side, y0, 0],
            [x0 + side, y0 + side, 0],
            [x0, y0 + side, 0],
            [x0, y0, -depth],
            [x0 + side, y0, -depth],
            [x0 + side, y0 + side, -depth],
            [x0, y0 + side, -depth],
        ]
        verts.extend(box)
        # 6 faces (quads as two tris? but tests expect faces count 24 = 4*6, so quads or triangles?
        # Mesh accepts faces as lists of indices. Tests say len(mesh.faces) == 24 for 4 boxes.
        # Use 6 quads per box.
        faces.extend([
            [base + 0, base + 1, base + 2, base + 3],  # bottom
            [base + 4, base + 7, base + 6, base + 5],  # top
            [base + 0, base + 4, base + 5, base + 1],
            [base + 1, base + 5, base + 6, base + 2],
            [base + 2, base + 6, base + 7, base + 3],
            [base + 3, base + 7, base + 4, base + 0],
        ])
        base += 8
    mesh = Mesh(vertices=verts, faces=faces, name="ResidualCorners")
    return {
        "mesh": mesh,
        "method": "pure_prisms",
        "residual_area": info["residual_area"],
        "notes": "corner prisms",
        "volume_estimate": info["residual_area"] * depth,
    }


def create_rough_finish_pair(
    width: float,
    height: float,
    depth: float,
    rough_tool_diameter: float = 12.0,
    finish_tool_diameter: float = 6.0,
    name_prefix: str = "Pocket",
    **kwargs,
) -> Tuple["ToolpathJob", "ToolpathJob"]:
    rough = ToolpathJob(
        operation="pocket",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=rough_tool_diameter,
        tool_number=1,
        name=f"{name_prefix} Rough",
        **kwargs,
    )
    finish = ToolpathJob(
        operation="pocket",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=finish_tool_diameter,
        tool_number=2,
        name=f"{name_prefix} Finish",
        rest_machining=True,
        previous_tool_diameter=rough_tool_diameter,
        **kwargs,
    )
    return rough, finish


def offset_profile_segments(segments: List[dict], offset: float) -> List[dict]:
    """Simple outward offset for closed line profiles (CCW assumed)."""
    if abs(offset) < 1e-9:
        return segments
    out = []
    for seg in segments:
        if seg["type"] != "line":
            out.append(seg)
            continue
        x1, y1 = seg["start"]
        x2, y2 = seg["end"]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length  # left normal
        out.append({
            "type": "line",
            "start": (x1 + nx * offset, y1 + ny * offset),
            "end": (x2 + nx * offset, y2 + ny * offset),
        })
    return out


def parse_gcode_paths(gcode: str) -> List[List[Tuple[float, float]]]:
    """Parse G-code into 2D path segments (lists of (x, y) points)."""
    segs: List[List[Tuple[float, float]]] = []
    current: List[Tuple[float, float]] = []
    x = y = 0.0
    for raw in gcode.splitlines():
        line = raw.strip().split(";")[0].strip()
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].upper() if parts else ""
        if cmd in ("G00", "G0", "G01", "G1"):
            nx, ny = x, y
            for p in parts[1:]:
                if p.upper().startswith("X"):
                    nx = float(p[1:])
                elif p.upper().startswith("Y"):
                    ny = float(p[1:])
            if cmd in ("G00", "G0") and current:
                segs.append(current)
                current = []
            current.append((nx, ny))
            x, y = nx, ny
    if current:
        segs.append(current)
    return segs


def _segment_start_direction(seg: dict) -> Tuple[float, float]:
    """Unit tangent vector at the start of a segment (direction of travel)."""
    if seg["type"] == "line":
        sx, sy = seg["start"]
        ex, ey = seg["end"]
        dx, dy = ex - sx, ey - sy
        length = math.hypot(dx, dy) or 1.0
        return dx / length, dy / length
    elif seg["type"] == "arc":
        # Tangent is perpendicular to radius, direction depends on sweep
        cx, cy = seg["center"]
        sx, sy = seg["start"]
        # radius vector from center to start
        rx, ry = sx - cx, sy - cy
        # for CCW (positive sweep usually G03), tangent is (-ry, rx)
        # we approximate based on end_angle vs start
        sa = seg.get("start_angle", 0.0)
        ea = seg.get("end_angle", sa)
        sweep = (ea - sa) % 360.0
        if sweep > 180:
            sweep -= 360
        # positive sweep = CCW
        if sweep >= 0:
            tx, ty = -ry, rx
        else:
            tx, ty = ry, -rx
        length = math.hypot(tx, ty) or 1.0
        return tx / length, ty / length
    return 1.0, 0.0


def _compute_lead_arc(
    end_point: Tuple[float, float],
    direction: Tuple[float, float],
    radius: float,
    sweep_deg: float = 90.0,
    is_lead_in: bool = True,
    side: str = "right",
    arc_cmd: str = "G03",
) -> Tuple[Tuple[float, float], str, float, float, float]:
    """Compute tangent lead arc geometry.

    Returns (approach_or_exit_point, gcmd, radius, i_offset, j_offset).
    i/j are the center offsets from the start of the arc move (for IJK format).
    Supports variable sweep angles.
    arc_cmd selects G02 (CW) or G03 (CCW); default G03 for compatibility.
    side selects left or right of the travel direction.
    """
    dx, dy = direction
    # Right normal of travel direction is (dy, -dx); left is (-dy, dx)
    if side == "left":
        base_nx, base_ny = -dy, dx
    else:
        base_nx, base_ny = dy, -dx
    if is_lead_in:
        nx, ny = base_nx, base_ny
    else:
        nx, ny = -base_nx, -base_ny
    # Center of the arc
    cx = end_point[0] + radius * nx
    cy = end_point[1] + radius * ny
    # Radius vector from center to the tangent point (profile start/end)
    rvx = end_point[0] - cx
    rvy = end_point[1] - cy
    # Rotate that vector by the sweep to locate the free end of the arc.
    # Sign depends on desired G-code direction: G03 = CCW (positive for lead-in),
    # G02 = CW (opposite rotation).
    cmd = (arc_cmd or "G03").upper()
    if cmd not in ("G02", "G03"):
        cmd = "G03"
    direction_sign = 1.0 if cmd == "G03" else -1.0
    base_rad = math.radians(sweep_deg if is_lead_in else -sweep_deg)
    rad = base_rad * direction_sign
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    arv_x = rvx * cos_a - rvy * sin_a
    arv_y = rvx * sin_a + rvy * cos_a
    ax = cx + arv_x
    ay = cy + arv_y
    # IJK from the free end (start of the G-code arc move)
    i = cx - ax
    j = cy - ay
    return (ax, ay), cmd, radius, i, j


def generate_sketch_profile_gcode(
    sketch,
    depth: float = 1.0,
    tool_diameter: float = 6.0,
    offset: float = 0.0,
    lead_in_radius: float = 0.0,
    lead_in_sweep: float = 90.0,
    lead_out_radius: float = 0.0,
    lead_out_sweep: float = 90.0,
    arc_format: str = "R",
    feed: float = 500.0,
    plunge_feed: float = 150.0,
    safe_z: float = 5.0,
    lead_side: str = "right",
    lead_arc_cmd: str = "G03",
) -> str:
    """Generate contour G-code from all Sketch profiles (lines + arcs).

    Supports multiple disconnected profiles. Lead-in / lead-out are true
    tangent arcs when radius > 0. Retracts to safe_z between profiles.
    lead_side selects the approach side ("left" or "right" of travel direction).
    lead_arc_cmd selects G02 (CW) or G03 (CCW) for the lead arcs (default G03).
    """
    from .sketch import extract_profile_segments
    profiles = extract_profile_segments(sketch)
    if not profiles:
        return "(no profile)\nM30\n"

    lines = [
        "G21",
        "G90",
        "G00 Z{:.3f}".format(safe_z),
    ]

    for prof_idx, profile in enumerate(profiles):
        segs = profile["segments"]
        if offset:
            segs = offset_profile_segments(segs, offset)
        if not segs:
            continue

        first = segs[0]
        start_pt = first.get("start", (0.0, 0.0))
        dir_vec = _segment_start_direction(first)

        # Lead-in
        if lead_in_radius > 0:
            approach, gcmd, r, i, j = _compute_lead_arc(
                start_pt, dir_vec, lead_in_radius, lead_in_sweep,
                is_lead_in=True, side=lead_side, arc_cmd=lead_arc_cmd,
            )
            lines.append(f"G00 X{approach[0]:.3f} Y{approach[1]:.3f}")
            if arc_format == "IJK":
                lines.append(f"{gcmd} X{start_pt[0]:.3f} Y{start_pt[1]:.3f} I{i:.3f} J{j:.3f} F{plunge_feed:.0f}")
            else:
                lines.append(f"{gcmd} X{start_pt[0]:.3f} Y{start_pt[1]:.3f} R{r:.3f} F{plunge_feed:.0f}")
        else:
            lines.append(f"G00 X{start_pt[0]:.3f} Y{start_pt[1]:.3f}")

        # Plunge
        lines.append(f"G01 Z-{depth:.3f} F{plunge_feed:.0f}")

        # Profile
        for seg in segs:
            if seg["type"] == "line":
                x, y = seg["end"]
                lines.append(f"G01 X{x:.3f} Y{y:.3f} F{feed:.0f}")
            elif seg["type"] == "arc":
                end = seg.get("end", (0, 0))
                center = seg.get("center", (0, 0))
                start = seg.get("start", (0, 0))
                if arc_format == "IJK":
                    i = center[0] - start[0]
                    j = center[1] - start[1]
                    lines.append(f"G03 X{end[0]:.3f} Y{end[1]:.3f} I{i:.3f} J{j:.3f} F{feed:.0f}")
                else:
                    r = seg.get("radius", 1.0)
                    lines.append(f"G03 X{end[0]:.3f} Y{end[1]:.3f} R{r:.3f} F{feed:.0f}")

        # Lead-out
        if lead_out_radius > 0 and segs:
            last = segs[-1]
            end_pt = last.get("end", start_pt)
            if last["type"] == "line":
                sx, sy = last["start"]
                ex, ey = last["end"]
                dx, dy = ex - sx, ey - sy
                length = math.hypot(dx, dy) or 1.0
                end_dir = (dx / length, dy / length)
            else:
                end_dir = dir_vec
            exit_pt, gcmd, r, i, j = _compute_lead_arc(
                end_pt, end_dir, lead_out_radius, lead_out_sweep,
                is_lead_in=False, side=lead_side, arc_cmd=lead_arc_cmd,
            )
            if arc_format == "IJK":
                lines.append(f"{gcmd} X{exit_pt[0]:.3f} Y{exit_pt[1]:.3f} I{i:.3f} J{j:.3f} F{feed:.0f}")
            else:
                lines.append(f"{gcmd} X{exit_pt[0]:.3f} Y{exit_pt[1]:.3f} R{r:.3f} F{feed:.0f}")

        # Retract before next profile
        if prof_idx < len(profiles) - 1:
            lines.append(f"G00 Z{safe_z:.3f}")

    lines.append(f"G00 Z{safe_z:.3f}")
    lines.append("M30")
    return "\n".join(lines) + "\n"


class ToolpathJob:
    """Schema-validated 2.5D toolpath job that can emit G-code."""

    def __init__(
        self,
        operation: str = "pocket",
        width: float = 50.0,
        height: float = 30.0,
        depth: float = 5.0,
        tool_diameter: float = 6.0,
        strategy: str = "concentric",
        stepover_fraction: float = 0.5,
        depth_of_cut: float = 1.0,
        feed: float = 500.0,
        plunge_feed: float = 150.0,
        safe_z: float = 5.0,
        spindle_speed: int = 12000,
        origin_x: float = 0.0,
        origin_y: float = 0.0,
        unit: str = "mm",
        name: str = "Toolpath",
        lead_in_length: float = 0.0,
        lead_out_length: float = 0.0,
        corner_radius: float = 0.0,
        adaptive_stepover: bool = False,
        adaptive_outer_factor: float = 0.45,
        compensation: str = "none",
        tool_number: int = 1,
        rest_machining: bool = False,
        previous_tool_diameter: float = 0.0,
        id: Optional[str] = None,
        metadata: Optional[dict] = None,
        **extra,
    ):
        data = {
            "operation": operation,
            "width": float(width),
            "height": float(height),
            "depth": float(depth),
            "tool_diameter": float(tool_diameter),
            "strategy": strategy,
            "stepover_fraction": float(stepover_fraction),
            "depth_of_cut": float(depth_of_cut),
            "feed": float(feed),
            "plunge_feed": float(plunge_feed),
            "safe_z": float(safe_z),
            "spindle_speed": int(spindle_speed),
            "origin_x": float(origin_x),
            "origin_y": float(origin_y),
            "unit": unit,
            "name": name,
            "lead_in_length": float(lead_in_length),
            "lead_out_length": float(lead_out_length),
            "corner_radius": float(corner_radius),
            "adaptive_stepover": bool(adaptive_stepover),
            "adaptive_outer_factor": float(adaptive_outer_factor),
            "compensation": compensation,
            "tool_number": int(tool_number),
            "rest_machining": bool(rest_machining),
            "previous_tool_diameter": float(previous_tool_diameter),
        }
        if id:
            data["id"] = id
        if metadata:
            data["metadata"] = metadata
        # Geometric checks
        if tool_diameter >= min(width, height) and operation == "pocket":
            raise ToolpathValidationError("tool diameter too large for pocket")
        validate_toolpath_data(data)
        self.data = data
        self.gcode: Optional[str] = None
        self.estimated_length: float = 0.0

    # Property accessors for convenience
    @property
    def operation(self) -> str:
        return self.data["operation"]

    @property
    def width(self) -> float:
        return self.data["width"]

    @property
    def height(self) -> float:
        return self.data["height"]

    @property
    def depth(self) -> float:
        return self.data["depth"]

    @property
    def tool_diameter(self) -> float:
        return self.data["tool_diameter"]

    @property
    def feed(self) -> float:
        return self.data.get("feed", 500.0)

    @feed.setter
    def feed(self, value: float) -> None:
        self.data["feed"] = float(value)

    @property
    def stepover_fraction(self) -> float:
        return self.data.get("stepover_fraction", 0.5)

    @stepover_fraction.setter
    def stepover_fraction(self, value: float) -> None:
        self.data["stepover_fraction"] = float(value)

    @property
    def depth_of_cut(self) -> float:
        return self.data.get("depth_of_cut", 1.0)

    @depth_of_cut.setter
    def depth_of_cut(self, value: float) -> None:
        self.data["depth_of_cut"] = float(value)

    @property
    def adaptive_stepover(self) -> bool:
        return self.data.get("adaptive_stepover", False)

    @adaptive_stepover.setter
    def adaptive_stepover(self, value: bool) -> None:
        self.data["adaptive_stepover"] = bool(value)

    # ... (the rest of the class and MultiSetupProgram remain unchanged; this is a partial for illustration -- in real call it would be full)
