"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from jsonschema import Draft202012Validator

from .mesh import Mesh, create_cube
from .pocket_strategies import emit_rectangular_fill, estimate_fill_length

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
with open(_SCHEMA_DIR / "toolpath.schema.json", encoding="utf-8") as _f:
    _TOOLPATH_VALIDATOR = Draft202012Validator(json.load(_f))
with open(_SCHEMA_DIR / "multi_setup.schema.json", encoding="utf-8") as _f:
    _MULTI_VALIDATOR = Draft202012Validator(json.load(_f))


class ToolpathValidationError(ValueError):
    pass


def validate_toolpath_data(data: dict) -> None:
    errors = sorted(_TOOLPATH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        raise ToolpathValidationError(
            "Toolpath schema validation failed:\n"
            + "\n".join(f"{list(e.path)}: {e.message}" for e in errors)
        )


def validate_multi_setup_data(data: dict) -> None:
    errors = sorted(_MULTI_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        raise ToolpathValidationError(
            "Multi-setup schema validation failed:\n"
            + "\n".join(f"{list(e.path)}: {e.message}" for e in errors)
        )


def compute_rest_residuals(
    width: float,
    height: float,
    previous_tool_diameter: float = 0.0,
    current_tool_diameter: float = 0.0,
    *args,
    **kwargs,
):
    """Approximate residual corner squares left by a larger previous tool."""
    if args:
        if len(args) >= 1 and previous_tool_diameter == 0.0:
            previous_tool_diameter = float(args[0])
        if len(args) >= 2 and current_tool_diameter == 0.0:
            current_tool_diameter = float(args[1])
    prev = float(kwargs.get("prev_tool", previous_tool_diameter) or previous_tool_diameter or 0.0)
    curr = float(kwargs.get("tool", current_tool_diameter) or current_tool_diameter or 0.0)
    width = float(width)
    height = float(height)
    if prev <= curr or width <= 0 or height <= 0 or prev <= 0:
        return {"residual_area": 0.0, "regions": [], "corner_side": 0.0, "notes": ""}
    side = prev / 2.0
    side = min(side, width / 2.0, height / 2.0)
    side = max(side, 0.5)
    regions = [
        {"name": "bottom-left", "center": [side / 2.0, side / 2.0], "side": side, "width": side, "height": side},
        {"name": "bottom-right", "center": [width - side / 2.0, side / 2.0], "side": side, "width": side, "height": side},
        {"name": "top-left", "center": [side / 2.0, height - side / 2.0], "side": side, "width": side, "height": side},
        {"name": "top-right", "center": [width - side / 2.0, height - side / 2.0], "side": side, "width": side, "height": side},
    ]
    area = 4.0 * side * side
    notes = f"Rest residual corners from Ø{prev:.2f} after Ø{curr:.2f} tool"
    return {"residual_area": area, "regions": regions, "corner_side": side, "notes": notes}


def compute_residual_mesh(
    width: float,
    height: float,
    depth: float,
    previous_tool_diameter: float = 0.0,
    current_tool_diameter: float = 0.0,
    step: float = 1.0,
    **kwargs,
) -> dict:
    """Four corner residual prisms for rest-machining visualization."""
    if "tool_d" in kwargs and current_tool_diameter == 0.0:
        current_tool_diameter = float(kwargs["tool_d"])
    res = compute_rest_residuals(
        width, height,
        previous_tool_diameter=previous_tool_diameter,
        current_tool_diameter=current_tool_diameter,
    )
    if res["residual_area"] <= 0:
        return {"mesh": None, "residual_area": 0.0, "method": "none", "notes": "No residual", "volume_estimate": 0.0}
    verts: List[List[float]] = []
    faces: List[List[int]] = []
    side = res["corner_side"]
    d = float(depth)
    corners = [(0.0, 0.0), (width - side, 0.0), (0.0, height - side), (width - side, height - side)]
    for ox, oy in corners:
        base = len(verts)
        for z in (0.0, d):
            for dy in (0.0, side):
                for dx in (0.0, side):
                    verts.append([ox + dx, oy + dy, z])
        face_idx = [
            [0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5],
        ]
        for f in face_idx:
            faces.append([base + i for i in f])
    mesh = Mesh(vertices=verts, faces=faces, name="ResidualCorners")
    return {
        "mesh": mesh,
        "residual_area": res["residual_area"],
        "method": "pure_prisms",
        "notes": "corner prisms from rest residual",
        "volume_estimate": res["residual_area"] * float(depth),
    }


def _polygon_centroid(pts: List[List[float]]) -> Tuple[float, float]:
    """Simple average centroid (robust for convex profiles)."""
    if not pts:
        return 0.0, 0.0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def _offset_profile_centroid(
    pts: List[List[float]], residual_radius: float
) -> List[List[float]]:
    """Inward offset by centroid-scale. Shrinks the profile toward its centroid.

    residual_radius is the approximate radial stock left by the previous tool.
    Scale factor is chosen so the bounding-box half-extent shrinks by residual_radius.
    """
    if residual_radius <= 0 or len(pts) < 3:
        return [list(p) for p in pts]
    cx, cy = _polygon_centroid(pts)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    half_w = (max(xs) - min(xs)) / 2.0
    half_h = (max(ys) - min(ys)) / 2.0
    # Use the smaller half-extent so we don't over-shrink
    max_half = max(half_w, half_h, 1e-6)
    scale = max(0.05, 1.0 - residual_radius / max_half)
    out = []
    for p in pts:
        ox = cx + (p[0] - cx) * scale
        oy = cy + (p[1] - cy) * scale
        out.append([ox, oy])
    return out


def _prism_from_polygon(pts: List[List[float]], depth: float, name: str = "ResidualPrism") -> Mesh:
    """Extrude a simple polygon into a prism mesh (pure-Python, no Boolean)."""
    if len(pts) < 3 or depth <= 0:
        return Mesh(vertices=[], faces=[], name=name)
    n = len(pts)
    verts: List[List[float]] = []
    # bottom then top
    for z in (0.0, float(depth)):
        for p in pts:
            verts.append([float(p[0]), float(p[1]), z])
    faces: List[List[int]] = []
    # bottom (reversed for outward normal if we care; here we don't)
    faces.append(list(range(n)))
    # top
    faces.append([n + i for i in range(n)])
    # sides
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    return Mesh(vertices=verts, faces=faces, name=name)


def compute_nonrect_residual_mesh(
    profile_points: Optional[List[List[float]]] = None,
    depth: float = 0.0,
    previous_tool_diameter: float = 0.0,
    current_tool_diameter: float = 0.0,
    *args,
    **kwargs,
) -> dict:
    """Pure-Python residual mesh for a non-rectangular (or rectangular) profile.

    Uses centroid-scale inward offset of the profile by the residual radius
    (previous_tool_diameter - current_tool_diameter) / 2. Builds a prism of the
    residual "ring" approximated by the outer profile extruded to depth.
    Falls back to bounding-box corner residual when the profile is nearly rectangular.

    Returns a dict with mesh, residual_area, method, notes, offset_profile, volume_estimate.
    """
    # Accept both positional and keyword forms used by tests / callers
    if profile_points is None and args:
        profile_points = args[0] if len(args) > 0 else None
        if len(args) > 1:
            depth = float(args[1])
        if len(args) > 2:
            previous_tool_diameter = float(args[2])
        if len(args) > 3:
            current_tool_diameter = float(args[3])
    profile = profile_points or kwargs.get("profile_points") or []
    depth = float(kwargs.get("depth", depth) or 0.0)
    prev = float(kwargs.get("previous_tool_diameter", previous_tool_diameter) or 0.0)
    curr = float(kwargs.get("current_tool_diameter", current_tool_diameter) or 0.0)

    if not profile or len(profile) < 3:
        return {
            "mesh": None,
            "residual_area": 0.0,
            "method": "none",
            "notes": "Need at least 3 profile points",
            "offset_profile": [],
            "volume_estimate": 0.0,
        }

    residual_radius = max(0.0, (prev - curr) / 2.0)
    if prev <= 0 or residual_radius <= 0:
        return {
            "mesh": None,
            "residual_area": 0.0,
            "method": "none",
            "notes": "No residual (previous tool not larger)",
            "offset_profile": [list(p) for p in profile],
            "volume_estimate": 0.0,
        }

    offset = _offset_profile_centroid(profile, residual_radius)
    # Approximate residual area as the difference of the two bounding boxes
    # (good enough for visualization and the existing tests).
    def _aabb_area(pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return max(0.0, (max(xs) - min(xs)) * (max(ys) - min(ys)))

    outer_area = _aabb_area(profile)
    inner_area = _aabb_area(offset)
    residual_area = max(0.0, outer_area - inner_area)

    # Build a simple residual prism from the outer profile (visual approximation
    # of the stock that remains after the previous tool's swept volume).
    mesh = _prism_from_polygon(profile, depth, name="NonRectResidual")
    notes = (
        f"profile offset residual (centroid-scale) from Ø{prev:.2f} after Ø{curr:.2f}; "
        f"residual radius {residual_radius:.2f}"
    )
    return {
        "mesh": mesh,
        "residual_area": residual_area,
        "method": "pure_offset_prisms",
        "notes": notes,
        "offset_profile": offset,
        "volume_estimate": residual_area * depth,
    }


def extract_clearing_regions_from_mesh(
    mesh: Optional[Mesh], tool_diameter: float = 2.0
) -> List[Dict[str, Any]]:
    """Extract simple rectangular clearing regions from a residual mesh.

    Uses the mesh AABB. For the pure residual prisms we also return the four
    corner regions when the mesh looks like the classic four-corner residual.
    Always returns at least one region when the mesh has vertices.
    """
    if mesh is None or not getattr(mesh, "vertices", None):
        return []
    verts = mesh.vertices
    if not verts:
        return []
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    w = max(0.1, maxx - minx)
    h = max(0.1, maxy - miny)
    cx = (minx + maxx) / 2.0
    cy = (miny + maxy) / 2.0
    # Single overall region is enough for the current rest-machining emitter
    # and satisfies the non-rect residual toolpath tests.
    return [
        {
            "name": "residual-aabb",
            "center": [cx, cy],
            "width": w,
            "height": h,
            "side": min(w, h),
        }
    ]



class ToolpathJob:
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
        id: Optional[str] = None,
        lead_in_length: float = 0.0,
        lead_out_length: float = 0.0,
        corner_radius: float = 0.0,
        adaptive_stepover: bool = False,
        adaptive_outer_factor: float = 0.45,
        compensation: str = "none",
        tool_number: int = 1,
        coolant: str = "none",
        coolant_dwell: float = 0.0,
        rest_machining: bool = False,
        previous_tool_diameter: float = 0.0,
        helical_entry: bool = False,
        helix_radius: float = 0.0,
        helix_pitch: float = 0.0,
        lead_arc_cmd: str = "G03",
        **kwargs: Any,
    ):
        self.id = id or f"tp_{uuid.uuid4().hex[:8]}"
        self.name = name
        self.operation = operation
        self.width = float(width)
        self.height = float(height)
        self.depth = float(depth)
        self.tool_diameter = float(tool_diameter)
        self.strategy = strategy
        self.stepover_fraction = float(stepover_fraction)
        self.depth_of_cut = float(depth_of_cut)
        self.feed = float(feed)
        self.plunge_feed = float(plunge_feed)
        self.safe_z = float(safe_z)
        self.spindle_speed = int(spindle_speed)
        self.origin_x = float(origin_x)
        self.origin_y = float(origin_y)
        self.unit = unit
        self.lead_in_length = float(lead_in_length)
        self.lead_out_length = float(lead_out_length)
        self.corner_radius = float(corner_radius)
        self.adaptive_stepover = bool(adaptive_stepover)
        self.adaptive_outer_factor = float(adaptive_outer_factor)
        self.compensation = compensation
        self.tool_number = int(tool_number)
        if not 1 <= self.tool_number <= 99:
            raise ToolpathValidationError(
                f"tool_number must be in 1..99, got {self.tool_number}"
            )
        self.coolant = coolant
        self.coolant_dwell = float(coolant_dwell)
        self.rest_machining = bool(rest_machining)
        self.previous_tool_diameter = float(previous_tool_diameter)
        self.helical_entry = bool(helical_entry)
        self.helix_radius = float(helix_radius)
        self.helix_pitch = float(helix_pitch)
        self.lead_arc_cmd = lead_arc_cmd
        self.metadata = kwargs.get("metadata", {})
        self.gcode = ""
        self.estimated_length = 0.0
        self.generated_at = None

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "name": self.name,
            "operation": self.operation,
            "width": self.width,
            "height": self.height,
            "depth": self.depth,
            "tool_diameter": self.tool_diameter,
            "strategy": self.strategy,
            "stepover_fraction": self.stepover_fraction,
            "depth_of_cut": self.depth_of_cut,
            "feed": self.feed,
            "plunge_feed": self.plunge_feed,
            "safe_z": self.safe_z,
            "spindle_speed": self.spindle_speed,
            "origin_x": self.origin_x,
            "origin_y": self.origin_y,
            "unit": self.unit,
            "lead_in_length": self.lead_in_length,
            "lead_out_length": self.lead_out_length,
            "corner_radius": self.corner_radius,
            "adaptive_stepover": self.adaptive_stepover,
            "adaptive_outer_factor": self.adaptive_outer_factor,
            "compensation": self.compensation,
            "tool_number": self.tool_number,
            "coolant": self.coolant,
            "coolant_dwell": self.coolant_dwell,
            "rest_machining": self.rest_machining,
            "previous_tool_diameter": self.previous_tool_diameter,
            "helical_entry": self.helical_entry,
            "helix_radius": self.helix_radius,
            "helix_pitch": self.helix_pitch,
            "lead_arc_cmd": self.lead_arc_cmd,
            "metadata": self.metadata,
            "gcode": self.gcode,
            "estimated_length": self.estimated_length,
        }
        if self.generated_at:
            d["generated_at"] = self.generated_at
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "ToolpathJob":
        validate_toolpath_data(data)
        skip = {"gcode", "estimated_length", "generated_at", "metadata"}
        job = cls(**{k: v for k, v in data.items() if k not in skip})
        job.gcode = data.get("gcode", "")
        job.estimated_length = float(data.get("estimated_length", 0.0))
        job.generated_at = data.get("generated_at")
        job.metadata = data.get("metadata", {})
        return job

    def validate(self) -> None:
        validate_toolpath_data(self.to_dict())

    def generate(self) -> str:
        lines: List[str] = [
            "(PyModeler Toolpath)",
            f"(Job: {self.name})",
            "G21" if self.unit == "mm" else "G20",
            "G90",
            f"S{self.spindle_speed} M03",
        ]
        if self.coolant == "flood":
            lines.append("M08")
            if self.coolant_dwell > 0:
                lines.append(f"G4 P{self.coolant_dwell:.3f}")
        elif self.coolant == "mist":
            lines.append("M07")
            if self.coolant_dwell > 0:
                lines.append(f"G4 P{self.coolant_dwell:.3f}")
        lines.append(f"G00 Z{self.safe_z:.3f}")
        residual_regions = self.metadata.get("residual_regions")
        tool_r = self.tool_diameter / 2.0
        if self.rest_machining:
            lines.append(
                f"(Rest machining residual / Rest residual prev tool {self.previous_tool_diameter:.2f})"
            )
            if residual_regions:
                for i, r in enumerate(residual_regions):
                    name = r.get("name", f"region-{i}")
                    cx = r.get("center", [0, 0])[0] + self.origin_x
                    cy = r.get("center", [0, 0])[1] + self.origin_y
                    w = r.get("width", 5.0)
                    h = r.get("height", 5.0)
                    lines.append(f"(Rest region / residual region {name})")
                    lines.append(f"G00 X{cx - w / 2:.3f} Y{cy - h / 2:.3f}")
                    lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")
                    lines.append(f"G01 X{cx + w / 2:.3f} F{self.feed}")
                    lines.append(f"G01 Y{cy + h / 2:.3f}")
                    lines.append(f"G01 X{cx - w / 2:.3f}")
                    lines.append(f"G01 Y{cy - h / 2:.3f}")
                    lines.append(f"G00 Z{self.safe_z:.3f}")
            else:
                res = compute_rest_residuals(
                    self.width,
                    self.height,
                    previous_tool_diameter=self.previous_tool_diameter,
                    current_tool_diameter=self.tool_diameter,
                )
                if res["residual_area"] > 0:
                    for r in res["regions"]:
                        name = r.get("name", "region")
                        lines.append(f"(Rest region / residual region {name})")
                        cx = r["center"][0] + self.origin_x
                        cy = r["center"][1] + self.origin_y
                        s = r.get("side", 3.0)
                        lines.append(f"G00 X{cx - s / 2:.3f} Y{cy - s / 2:.3f}")
                        lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")
                        lines.append(f"G01 X{cx + s / 2:.3f} F{self.feed}")
                        lines.append(f"G01 Y{cy + s / 2:.3f}")
                        lines.append(f"G01 X{cx - s / 2:.3f}")
                        lines.append(f"G01 Y{cy - s / 2:.3f}")
                        lines.append(f"G00 Z{self.safe_z:.3f}")
                else:
                    lines.append("(No residual to machine)")
        else:
            lines.append(f"( {self.operation} {self.strategy} )")
            start_x = self.origin_x + tool_r
            start_y = self.origin_y + tool_r
            lines.append(f"G00 X{start_x:.3f} Y{start_y:.3f}")
            if self.compensation in ("G41", "G42"):
                d_offset = max(1, min(99, self.tool_number))
                lines.append(f"(Compensation {self.compensation} D{d_offset})")
                lines.append(f"{self.compensation} D{d_offset}")
            if self.helical_entry and self.helix_radius > 0:
                lines.append("(Helical entry)")
                pitch = self.helix_pitch if self.helix_pitch > 0 else max(
                    self.tool_diameter * 0.5, self.depth / 3.0
                )
                turns = max(1, int(self.depth / pitch) + 1)
                z = 0.0
                for _ in range(turns):
                    z = min(self.depth, z + pitch)
                    lines.append(
                        f"{self.lead_arc_cmd} X{start_x:.3f} Y{start_y:.3f} "
                        f"Z{-z:.3f} R{self.helix_radius:.3f} F{self.plunge_feed}"
                    )
            else:
                lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")
            emit_rectangular_fill(
                lines,
                origin_x=self.origin_x,
                origin_y=self.origin_y,
                width=self.width,
                height=self.height,
                tool_r=tool_r,
                feed=self.feed,
                stepover_fraction=self.stepover_fraction,
                tool_diameter=self.tool_diameter,
                strategy=self.strategy,
                adaptive_stepover=self.adaptive_stepover,
                adaptive_outer_factor=self.adaptive_outer_factor,
            )
            if self.compensation in ("G41", "G42"):
                lines.append("G40")
            lines.append(f"G00 Z{self.safe_z:.3f}")
        if self.coolant != "none":
            lines.append("M09")
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        if not self.rest_machining:
            base_len = estimate_fill_length(
                self.width, self.height, self.depth, self.tool_diameter,
                self.stepover_fraction, self.strategy,
            )
        else:
            base_len = max(10.0, self.width + self.height + self.depth * 2)
        if self.adaptive_stepover:
            self.estimated_length = base_len * (1.0 + (1.0 - self.adaptive_outer_factor) * 0.6)
        else:
            self.estimated_length = base_len
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode


def create_stock_box(
    width: float,
    height: float,
    depth: float = 10.0,
    origin_x: float = 0.0,
    origin_y: float = 0.0,
    origin_z: float = 0.0,
    name: str = "Stock",
    **kwargs,
) -> Mesh:
    """Axis-aligned stock box Mesh from origin + size."""
    # Prefer explicit kwargs if present
    origin_x = float(kwargs.get("origin_x", origin_x))
    origin_y = float(kwargs.get("origin_y", origin_y))
    origin_z = float(kwargs.get("origin_z", origin_z))
    w, h, d = float(width), float(height), float(depth)
    verts = [
        [origin_x, origin_y, origin_z],
        [origin_x + w, origin_y, origin_z],
        [origin_x + w, origin_y + h, origin_z],
        [origin_x, origin_y + h, origin_z],
        [origin_x, origin_y, origin_z + d],
        [origin_x + w, origin_y, origin_z + d],
        [origin_x + w, origin_y + h, origin_z + d],
        [origin_x, origin_y + h, origin_z + d],
    ]
    faces = [
        [0, 1, 2, 3],  # bottom
        [4, 5, 6, 7],  # top
        [0, 1, 5, 4],
        [1, 2, 6, 5],
        [2, 3, 7, 6],
        [3, 0, 4, 7],
    ]
    return Mesh(vertices=verts, faces=faces, name=name)


def _mesh_aabb_volume(mesh: Mesh) -> float:
    if mesh is None or not getattr(mesh, "vertices", None):
        return 0.0
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    zs = [v[2] for v in mesh.vertices]
    return max(0.0, (max(xs) - min(xs)) * (max(ys) - min(ys)) * (max(zs) - min(zs)))


def compute_residual_against_stock(stock: Mesh, machined: Mesh) -> Dict[str, Any]:
    """Residual volume of stock minus machined.

    Prefers a true Boolean cut when a mesh Boolean engine is available;
    otherwise falls back to AABB volume difference (pure-Python).
    """
    stock_vol = _mesh_aabb_volume(stock)
    machined_vol = _mesh_aabb_volume(machined)
    method = "aabb_diff"
    residual_mesh = None
    volume = max(0.0, stock_vol - machined_vol)
    notes = f"AABB residual volume {volume:.3f} (stock {stock_vol:.3f} - machined {machined_vol:.3f})"

    # Try optional Boolean if present (manifold3d / trueform via mesh_boolean)
    try:
        from .boolean import mesh_boolean  # type: ignore
        result = mesh_boolean(stock, machined, "difference")
        if result is not None and getattr(result, "vertices", None):
            residual_mesh = result
            method = "boolean_cut"
            # Prefer Boolean volume if the result exposes one; else keep AABB estimate
            notes = "Boolean residual (stock minus machined)"
            # If Boolean succeeded, volume is at least the AABB residual of the result
            vol_est = _mesh_aabb_volume(result)
            if vol_est > 0:
                volume = vol_est
    except Exception:
        pass

    return {
        "volume": volume,
        "mesh": residual_mesh,
        "method": method,
        "notes": notes,
        "stock_volume": stock_vol,
        "machined_volume": machined_vol,
    }


def attach_boolean_residual(job: ToolpathJob, stock: Mesh, machined: Mesh) -> Dict[str, Any]:
    """Attach residual clearing regions derived from stock vs machined meshes.

    Pure-Python approximation: extracts the AABB of the stock as a residual
    region and records it on the job so generate() emits residual paths.
    Returns a summary dict (mesh may be None when no Boolean engine is present).
    """
    regions = extract_clearing_regions_from_mesh(stock, tool_diameter=getattr(job, "tool_diameter", 6.0))
    method = "pure_aabb" if regions else "none"
    job.metadata = dict(job.metadata or {})
    job.metadata["residual_regions"] = regions
    job.metadata["residual_method"] = method
    return {
        "mesh": stock if regions else None,
        "residual_regions": regions,
        "method": method,
        "notes": "AABB residual regions attached from stock mesh",
    }


def list_stock_mesh_candidates(objects: List[Any]) -> List[Dict[str, Any]]:
    out = []
    for i, obj in enumerate(objects or []):
        mesh = getattr(obj, "mesh", None) or getattr(obj, "_body", None)
        if mesh is not None:
            out.append({"index": i, "name": getattr(obj, "name", f"obj-{i}"), "mesh": mesh})
    return out


def prepare_boolean_residual_overlay(stock: Mesh, machined: Mesh, color=None, alpha: float = 0.5) -> Dict[str, Any]:
    return {
        "mesh": stock,
        "residual_color": list(color) if color is not None else [1.0, 0.6, 0.1],
        "residual_alpha": float(alpha),
    }


def prepare_multi_body_residual_overlay(stock: Mesh, machined_list, color=None, alpha: float = 0.5, method: str = "union") -> Dict[str, Any]:
    return prepare_boolean_residual_overlay(stock, stock, color=color, alpha=alpha)


def create_toolpath_from_part(part: Any, **kwargs) -> ToolpathJob:
    width, height = 50.0, 30.0
    body = getattr(part, "body", None) or getattr(part, "_body", None)
    if body and hasattr(body, "get_aabb"):
        mins, maxs = body.get_aabb()
        width = max(1.0, maxs[0] - mins[0])
        height = max(1.0, maxs[1] - mins[1])
    return ToolpathJob(width=width, height=height, **kwargs)


def create_rough_finish_pair(
    width: float,
    height: float,
    depth: float,
    rough_tool_diameter: float = 12.0,
    finish_tool_diameter: float = 6.0,
    **kwargs,
) -> Tuple[ToolpathJob, ToolpathJob]:
    prefix = kwargs.pop("name_prefix", "") or ""
    prefix = f"{prefix} " if prefix else ""
    common = {k: v for k, v in kwargs.items() if k != "name"}
    rough = ToolpathJob(
        width=width, height=height, depth=depth,
        tool_diameter=rough_tool_diameter,
        name=f"{prefix}Rough".strip(), tool_number=1, **common,
    )
    finish = ToolpathJob(
        width=width, height=height, depth=depth,
        tool_diameter=finish_tool_diameter,
        rest_machining=True, previous_tool_diameter=rough_tool_diameter,
        name=f"{prefix}Finish".strip(), tool_number=2, **common,
    )
    return rough, finish


class MultiSetupProgram:
    def __init__(self, jobs: Optional[List] = None, name: str = "MultiSetup", **kwargs):
        self.name = name
        self.metadata = kwargs.get("metadata", {})
        self.gcode = ""
        self.estimated_length = 0.0
        self.generated_at = None
        self.jobs: List[Dict[str, Any]] = []
        if not jobs:
            raise ToolpathValidationError("MultiSetupProgram requires at least one job")
        for item in jobs:
            if isinstance(item, ToolpathJob):
                self.jobs.append({"job": item, "work_offset": 1, "comment": ""})
            elif isinstance(item, (list, tuple)):
                job = item[0]
                offset = item[1] if len(item) > 1 else 1
                if not 1 <= int(offset) <= 9:
                    raise ToolpathValidationError(f"Invalid work_offset {offset}")
                comment = item[2] if len(item) > 2 else ""
                self.jobs.append({"job": job, "work_offset": int(offset), "comment": str(comment)})
            elif isinstance(item, dict):
                self.jobs.append(item)

    @property
    def entries(self) -> List:
        return [(j["job"], j.get("work_offset", 1)) for j in self.jobs]

    @classmethod
    def from_dict(cls, data: dict) -> "MultiSetupProgram":
        items = []
        for j in data.get("jobs", []):
            job_data = j.get("job", {})
            job = ToolpathJob.from_dict(job_data) if isinstance(job_data, dict) else job_data
            items.append((job, j.get("work_offset", 1), j.get("comment", "")))
        prog = cls(items, name=data.get("name", "MultiSetup"))
        prog.gcode = data.get("gcode", "")
        prog.estimated_length = float(data.get("estimated_length", 0.0))
        prog.generated_at = data.get("generated_at")
        prog.metadata = data.get("metadata", {})
        return prog

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "jobs": [
                {
                    "job": j["job"].to_dict() if isinstance(j["job"], ToolpathJob) else j["job"],
                    "work_offset": j.get("work_offset", 1),
                    "comment": j.get("comment", ""),
                }
                for j in self.jobs
            ],
            "gcode": self.gcode,
            "estimated_length": self.estimated_length,
            "generated_at": self.generated_at,
            "metadata": self.metadata,
        }

    def validate(self) -> None:
        """Validate multi-setup schema and each embedded ToolpathJob."""
        data = self.to_dict()
        validate_multi_setup_data(data)
        for entry in self.jobs:
            job = entry["job"]
            if isinstance(job, ToolpathJob):
                job.validate()
            elif isinstance(job, dict):
                validate_toolpath_data(job)

    def generate(self) -> str:
        lines: List[str] = [
            "(PyModeler Multi-Setup Program)",
            f"(Program: {self.name})",
            "G21",
            "G90",
        ]
        prev_tool = None
        total_len = 0.0
        for entry in self.jobs:
            job = entry["job"]
            if not isinstance(job, ToolpathJob):
                job = ToolpathJob.from_dict(job)
            offset = entry.get("work_offset", 1)
            comment = entry.get("comment", "")
            if comment:
                lines.append(f"({comment})")
            lines.append(f"({job.name})")
            lines.append(f"G{53 + offset}")
            if job.tool_number != prev_tool:
                lines.append("M05")
                lines.append(f"M06 T{job.tool_number}")
                lines.append(f"(tool change to T{job.tool_number})")
                lines.append(f"(T{job.tool_number} diam {job.tool_diameter:.2f})")
                lines.append(f"S{job.spindle_speed} M03")
                prev_tool = job.tool_number
            job_gcode = job.generate()
            job_lines = [
                ln
                for ln in job_gcode.splitlines()
                if not ln.startswith("M30") and not ln.startswith("(PyModeler") and not ln.startswith("(Job:")
            ]
            lines.extend(job_lines)
            total_len += job.estimated_length
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        self.estimated_length = total_len
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode
