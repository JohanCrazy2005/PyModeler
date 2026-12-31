"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Generates simple 2.5D pocket/contour G-code with origin offsets, coolant, helical entry stubs, etc.
Includes stock-driven factories, facing overshoot, adaptive stepover estimates, and rest-machining residuals.
Supports non-rectangular residual meshes via profile offset and Boolean residual integration into rest-machining.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import jsonschema
from jsonschema import Draft202012Validator

from .mesh import Mesh, create_cube
from .pocket_strategies import emit_rectangular_fill, estimate_fill_length

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_TOOLPATH_SCHEMA_PATH = _SCHEMA_DIR / "toolpath.schema.json"
_MULTI_SCHEMA_PATH = _SCHEMA_DIR / "multi_setup.schema.json"

with open(_TOOLPATH_SCHEMA_PATH, encoding="utf-8") as f:
    TOOLPATH_SCHEMA = json.load(f)
with open(_MULTI_SCHEMA_PATH, encoding="utf-8") as f:
    MULTI_SETUP_SCHEMA = json.load(f)

_TOOLPATH_VALIDATOR = Draft202012Validator(TOOLPATH_SCHEMA)
_MULTI_VALIDATOR = Draft202012Validator(MULTI_SETUP_SCHEMA)


class ToolpathValidationError(ValueError):
    """Raised when toolpath data fails schema validation."""


def validate_toolpath_data(data: dict) -> None:
    """Validate a dict against the ToolpathJob JSON Schema."""
    errors = sorted(_TOOLPATH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise ToolpathValidationError("Toolpath schema validation failed:\n" + "\n".join(messages))


def validate_multi_setup_data(data: dict) -> None:
    """Validate a dict against the MultiSetupProgram JSON Schema."""
    errors = sorted(_MULTI_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise ToolpathValidationError("Multi-setup schema validation failed:\n" + "\n".join(messages))


class ToolpathJob:
    """Schema-validated simple 2.5D toolpath job that emits G-code."""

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
        self.coolant = coolant
        self.coolant_dwell = float(coolant_dwell)
        self.rest_machining = bool(rest_machining)
        self.previous_tool_diameter = float(previous_tool_diameter)
        self.helical_entry = bool(helical_entry)
        self.helix_radius = float(helix_radius)
        self.helix_pitch = float(helix_pitch)
        self.lead_arc_cmd = lead_arc_cmd
        self.gcode = ""
        self.estimated_length = 0.0
        self.generated_at = None
        self.metadata = kwargs.get("metadata", {})
        for k, v in kwargs.items():
            if not hasattr(self, k):
                setattr(self, k, v)
        self.validate()

    def validate(self) -> None:
        validate_toolpath_data(self.to_dict())

    def to_dict(self) -> dict:
        data: Dict[str, Any] = {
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
            "gcode": self.gcode or "",
            "estimated_length": self.estimated_length,
            "metadata": self.metadata or {},
        }
        if self.generated_at:
            data["generated_at"] = self.generated_at
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "ToolpathJob":
        """Reconstruct a ToolpathJob from a validated dict (schema or to_dict output)."""
        # Strip computed fields that are not constructor args if present
        kwargs = {k: v for k, v in data.items() if k not in ("gcode", "estimated_length", "generated_at")}
        job = cls(**kwargs)
        job.gcode = data.get("gcode", "")
        job.estimated_length = float(data.get("estimated_length", 0.0))
        job.generated_at = data.get("generated_at")
        return job

    def generate(self) -> str:
        """Generate simple G-code. When rest_machining is on, emit residual-only paths.
        Prefers residual_regions from Boolean or non-rect residual when present in metadata.
        Supports helical entry (when enabled) and adaptive stepover length estimates.
        Non-rest jobs use pocket strategy (concentric loop or zigzag raster fill).
        """
        lines: List[str] = []
        lines.append("(PyModeler Toolpath)")
        lines.append(f"(Job: {self.name})")
        if self.unit == "mm":
            lines.append("G21")
        else:
            lines.append("G20")
        lines.append("G90")
        lines.append(f"S{self.spindle_speed} M03")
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
            lines.append(f"(Rest machining residual prev tool {self.previous_tool_diameter:.2f})")
            if residual_regions:
                lines.append(f"(Boolean residual / non-rect residual regions: {len(residual_regions)})")
                for i, r in enumerate(residual_regions):
                    name = r.get("name", f"region-{i}")
                    cx = r.get("center", [0, 0])[0] + self.origin_x
                    cy = r.get("center", [0, 0])[1] + self.origin_y
                    w = r.get("width", 5.0)
                    h = r.get("height", 5.0)
                    lines.append(f"(residual region {name})")
                    lines.append(f"G00 X{cx - w/2:.3f} Y{cy - h/2:.3f}")
                    lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")
                    lines.append(f"G01 X{cx + w/2:.3f} F{self.feed}")
                    lines.append(f"G01 Y{cy + h/2:.3f}")
                    lines.append(f"G01 X{cx - w/2:.3f}")
                    lines.append(f"G01 Y{cy - h/2:.3f}")
                    lines.append(f"G00 Z{self.safe_z:.3f}")
            else:
                res = compute_rest_residuals(
                    self.width, self.height,
                    self.previous_tool_diameter, self.tool_diameter
                )
                if res["residual_area"] > 0:
                    lines.append("(Rest residual corner regions)")
                    for r in res["regions"]:
                        lines.append(f"(Rest region {r['name']})")
                        cx = r["center"][0] + self.origin_x
                        cy = r["center"][1] + self.origin_y
                        s = r.get("side", 3.0)
                        lines.append(f"G00 X{cx - s/2:.3f} Y{cy - s/2:.3f}")
                        lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")
                        lines.append(f"G01 X{cx + s/2:.3f} F{self.feed}")
                        lines.append(f"G01 Y{cy + s/2:.3f}")
                        lines.append(f"G01 X{cx - s/2:.3f}")
                        lines.append(f"G01 Y{cy - s/2:.3f}")
                        lines.append(f"G00 Z{self.safe_z:.3f}")
                else:
                    lines.append("(No residual to machine)")
        else:
            lines.append(f"( {self.operation} {self.strategy} )")
            # Inset by tool radius for pocket/contour start
            start_x = self.origin_x + tool_r
            start_y = self.origin_y + tool_r
            lines.append(f"G00 X{start_x:.3f} Y{start_y:.3f}")

            # Helical entry refinements
            if self.helical_entry and self.helix_radius > 0:
                pitch = self.helix_pitch if self.helix_pitch > 0 else max(self.tool_diameter * 0.5, self.depth / 3.0)
                turns = max(1, int(self.depth / pitch) + 1)
                lines.append(f"(Helical entry r={self.helix_radius:.2f} pitch={pitch:.2f} turns={turns})")
                # Simple helix approximation with successive arcs
                z = 0.0
                for t in range(turns):
                    z = min(self.depth, z + pitch)
                    # Approximate helix with G03 arc (lead_arc_cmd)
                    lines.append(f"{self.lead_arc_cmd} X{start_x:.3f} Y{start_y:.3f} Z{-z:.3f} R{self.helix_radius:.3f} F{self.plunge_feed}")
            else:
                lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")

            # Rectangular fill strategy (concentric single loop or zigzag raster)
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
            lines.append(f"G00 Z{self.safe_z:.3f}")

        if self.coolant != "none":
            lines.append("M09")
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"

        # Adaptive stepover increases estimated path length (denser outer passes)
        if not self.rest_machining:
            base_len = estimate_fill_length(
                self.width, self.height, self.depth, self.tool_diameter,
                self.stepover_fraction, self.strategy,
            )
        else:
            base_len = max(10.0, self.width + self.height + self.depth * 2)
        if self.adaptive_stepover:
            factor = 1.0 + (1.0 - self.adaptive_outer_factor) * 0.6  # denser when outer factor smaller
            self.estimated_length = base_len * factor
        else:
            self.estimated_length = base_len
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode


def create_stock_box(
    width: float,
    height: float,
    depth: float,
    origin_x: float = 0.0,
    origin_y: float = 0.0,
    origin_z: float = 0.0,
    name: str = "Stock",
) -> Mesh:
    """Create a simple box mesh representing stock."""
    mesh = create_cube(size=1.0, name=name)
    mesh.vertices = [
        [origin_x, origin_y, origin_z],
        [origin_x + width, origin_y, origin_z],
        [origin_x + width, origin_y + height, origin_z],
        [origin_x, origin_y + height, origin_z],
        [origin_x, origin_y, origin_z + depth],
        [origin_x + width, origin_y, origin_z + depth],
        [origin_x + width, origin_y + height, origin_z + depth],
        [origin_x, origin_y + height, origin_z + depth],
    ]
    mesh.faces = [
        [0, 1, 2], [0, 2, 3],
        [4, 6, 5], [4, 7, 6],
        [0, 4, 5], [0, 5, 1],
        [1, 5, 6], [1, 6, 2],
        [2, 6, 7], [2, 7, 3],
        [3, 7, 4], [3, 4, 0],
    ]
    mesh.name = name
    mesh.validate()
    return mesh


def compute_residual_against_stock(stock: Mesh, machined: Mesh) -> Dict[str, Any]:
    """Compute residual volume of stock minus machined.
    Prefers Boolean cut when available; falls back to AABB volume difference.
    """
    try:
        from .boolean import mesh_boolean
        residual_mesh = mesh_boolean(stock, machined, "cut")
        method = "boolean_cut"
        if residual_mesh and hasattr(residual_mesh, "get_aabb"):
            mins, maxs = residual_mesh.get_aabb()
            vol = max(0.0, (maxs[0] - mins[0]) * (maxs[1] - mins[1]) * (maxs[2] - mins[2]))
        else:
            vol = 0.0
    except Exception:
        residual_mesh = None
        method = "aabb_diff"
        s_mins, s_maxs = stock.get_aabb()
        m_mins, m_maxs = machined.get_aabb()
        stock_vol = (s_maxs[0] - s_mins[0]) * (s_maxs[1] - s_mins[1]) * (s_maxs[2] - s_mins[2])
        mach_vol = (m_maxs[0] - m_mins[0]) * (m_maxs[1] - m_mins[1]) * (m_maxs[2] - m_mins[2])
        vol = max(0.0, stock_vol - mach_vol)

    s_mins, s_maxs = stock.get_aabb()
    stock_vol = (s_maxs[0] - s_mins[0]) * (s_maxs[1] - s_mins[1]) * (s_maxs[2] - s_mins[2])
    m_mins, m_maxs = machined.get_aabb()
    mach_vol = (m_maxs[0] - m_mins[0]) * (m_maxs[1] - m_mins[1]) * (m_maxs[2] - m_mins[2])

    return {
        "mesh": residual_mesh,
        "volume": vol,
        "method": method,
        "notes": f"Residual via {method}",
        "stock_volume": stock_vol,
        "machined_volume": mach_vol,
    }


def extract_clearing_regions_from_mesh(mesh: Optional[Mesh], tool_diameter: float = 2.0) -> List[Dict[str, Any]]:
    """Extract simple clearing regions (AABBs inset by tool) from a residual mesh."""
    if mesh is None:
        return []
    try:
        mins, maxs = mesh.get_aabb()
        w = maxs[0] - mins[0]
        h = maxs[1] - mins[1]
        if w < tool_diameter * 0.5 or h < tool_diameter * 0.5:
            return []
        inset = tool_diameter * 0.5
        return [{
            "name": "clearing-region",
            "center": [(mins[0] + maxs[0]) / 2, (mins[1] + maxs[1]) / 2],
            "width": max(0.1, w - inset),
            "height": max(0.1, h - inset),
        }]
    except Exception:
        return []


def attach_boolean_residual(job: ToolpathJob, stock: Mesh, machined: Mesh) -> Dict[str, Any]:
    """Compute residual against stock and attach clearing regions to the job for rest machining."""
    result = compute_residual_against_stock(stock, machined)
    regions = extract_clearing_regions_from_mesh(result.get("mesh"), job.tool_diameter)
    job.metadata["residual_regions"] = regions
    job.metadata["residual_method"] = result.get("method", "unknown")
    job.metadata["residual_volume"] = result.get("volume", 0.0)
    return result


def compute_rest_residuals(
    width: float,
    height: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> Dict[str, Any]:
    """Classic rectangular corner residual calculation."""
    if previous_tool_diameter <= 0 or previous_tool_diameter <= current_tool_diameter:
        return {"residual_area": 0.0, "regions": [], "corner_side": 0.0, "notes": "No residual"}
    corner_side = previous_tool_diameter / 2.0
    regions = [
        {"name": "bottom-left", "center": [corner_side / 2, corner_side / 2], "side": corner_side},
        {"name": "bottom-right", "center": [width - corner_side / 2, corner_side / 2], "side": corner_side},
        {"name": "top-left", "center": [corner_side / 2, height - corner_side / 2], "side": corner_side},
        {"name": "top-right", "center": [width - corner_side / 2, height - corner_side / 2], "side": corner_side},
    ]
    area = 4 * corner_side * corner_side
    notes = f"Corner residuals from Ø{previous_tool_diameter:.2f} to Ø{current_tool_diameter:.2f}"
    return {
        "residual_area": area,
        "regions": regions,
        "corner_side": corner_side,
        "notes": notes,
    }


def compute_residual_mesh(
    width: float,
    height: float,
    depth: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> Dict[str, Any]:
    """Create a mesh of four corner residual prisms for a rectangular pocket."""
    res = compute_rest_residuals(width, height, previous_tool_diameter, current_tool_diameter)
    if res["residual_area"] <= 0:
        return {"mesh": None, "method": "none", "residual_area": 0.0, "notes": "No residual", "volume_estimate": 0.0}
    verts: List[List[float]] = []
    faces: List[List[int]] = []
    side = res["corner_side"]
    positions = [
        (0.0, 0.0),
        (width - side, 0.0),
        (0.0, height - side),
        (width - side, height - side),
    ]
    for i, (ox, oy) in enumerate(positions):
        base = len(verts)
        box_verts = [
            [ox, oy, 0], [ox + side, oy, 0], [ox + side, oy + side, 0], [ox, oy + side, 0],
            [ox, oy, depth], [ox + side, oy, depth], [ox + side, oy + side, depth], [ox, oy + side, depth],
        ]
        verts.extend(box_verts)
        box_faces = [
            [base+0, base+1, base+2, base+3],
            [base+4, base+7, base+6, base+5],
            [base+0, base+4, base+5, base+1],
            [base+1, base+5, base+6, base+2],
            [base+2, base+6, base+7, base+3],
            [base+3, base+7, base+4, base+0],
        ]
        faces.extend(box_faces)
    mesh = Mesh(vertices=verts, faces=faces, name="ResidualCorners")
    mesh.validate()
    return {
        "mesh": mesh,
        "method": "pure_prisms",
        "residual_area": res["residual_area"],
        "notes": "corner prisms",
        "volume_estimate": res["residual_area"] * depth,
    }


def compute_nonrect_residual_mesh(
    profile_points: List[List[float]],
    depth: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> Dict[str, Any]:
    """Inward offset a closed profile by (prev - curr)/2 and extrude a residual prism."""
    if not profile_points or len(profile_points) < 3:
        return {
            "mesh": None,
            "method": "none",
            "offset_profile": [],
            "residual_area": 0.0,
            "notes": "Profile needs at least 3 points",
        }
    if previous_tool_diameter <= current_tool_diameter or previous_tool_diameter <= 0:
        return {
            "mesh": None,
            "method": "none",
            "offset_profile": [],
            "residual_area": 0.0,
            "notes": "No residual (tools equal or no previous)",
        }
    offset = (previous_tool_diameter - current_tool_diameter) / 2.0
    n = len(profile_points)
    offset_profile: List[List[float]] = []
    for i in range(n):
        prev = profile_points[(i - 1) % n]
        curr = profile_points[i]
        nxt = profile_points[(i + 1) % n]
        v1 = [curr[0] - prev[0], curr[1] - prev[1]]
        v2 = [nxt[0] - curr[0], nxt[1] - curr[1]]
        def perp(vx, vy):
            length = (vx*vx + vy*vy) ** 0.5 or 1.0
            return [-vy / length, vx / length]
        p1 = perp(*v1)
        p2 = perp(*v2)
        ix = (p1[0] + p2[0]) / 2
        iy = (p1[1] + p2[1]) / 2
        ilen = (ix*ix + iy*iy) ** 0.5 or 1.0
        ix, iy = ix / ilen, iy / ilen
        cx = sum(p[0] for p in profile_points) / n
        cy = sum(p[1] for p in profile_points) / n
        toward = [cx - curr[0], cy - curr[1]]
        tlen = (toward[0]**2 + toward[1]**2) ** 0.5 or 1.0
        toward = [toward[0]/tlen, toward[1]/tlen]
        if ix * toward[0] + iy * toward[1] < 0:
            ix, iy = -ix, -iy
        offset_profile.append([curr[0] + ix * offset, curr[1] + iy * offset])

    verts: List[List[float]] = []
    faces: List[List[int]] = []
    for p in offset_profile:
        verts.append([p[0], p[1], 0.0])
    for p in offset_profile:
        verts.append([p[0], p[1], depth])
    for i in range(n - 2):
        faces.append([0, i + 1, i + 2])
        faces.append([n, n + i + 2, n + i + 1])
    for i in range(n):
        a, b = i, (i + 1) % n
        faces.append([a, b, n + b])
        faces.append([a, n + b, n + a])
    mesh = Mesh(vertices=verts, faces=faces, name="NonRectResidual")
    try:
        mesh.validate()
    except Exception:
        mesh = None
    residual_area = max(0.1, n * offset * 2.0)
    return {
        "mesh": mesh,
        "method": "pure_offset_prisms",
        "offset_profile": offset_profile,
        "residual_area": residual_area,
        "notes": "Non-rectangular residual via profile offset + prism",
        "volume_estimate": residual_area * depth,
    }


def list_stock_mesh_candidates(objects: List[Any]) -> List[Dict[str, Any]]:
    """Return candidate stock meshes, preferring those whose name contains 'stock'."""
    cands = []
    for obj in objects:
        mesh = getattr(obj, "mesh", None)
        name = getattr(obj, "name", "") or ""
        if mesh is not None:
            cands.append({"name": name, "mesh": mesh, "score": 1 if "stock" in name.lower() else 0})
    cands.sort(key=lambda c: -c["score"])
    return cands


def prepare_boolean_residual_overlay(
    stock: Mesh,
    machined: Mesh,
    color: Optional[List[float]] = None,
    alpha: float = 0.35,
) -> Dict[str, Any]:
    """Wrap residual computation and return overlay-ready dict.

    Optional color/alpha override the default orange semi-transparent residual.
    """
    result = compute_residual_against_stock(stock, machined)
    return {
        "mesh": result.get("mesh"),
        "volume": result.get("volume", 0.0),
        "method": result.get("method", "none"),
        "residual_color": list(color) if color is not None else [1.0, 0.6, 0.1],
        "residual_alpha": float(alpha),
        "notes": result.get("notes", ""),
    }


def prepare_multi_body_residual_overlay(
    stock: Mesh,
    machined_list: List[Mesh],
    color: Optional[List[float]] = None,
    alpha: float = 0.35,
) -> Dict[str, Any]:
    """Subtract multiple machined bodies from stock (successive residual).

    Prefers Boolean difference when available; falls back to AABB volume math
    while keeping the last successful residual mesh. Returns the same overlay
    dict shape as prepare_boolean_residual_overlay.
    """
    if not machined_list:
        return prepare_boolean_residual_overlay(stock, stock, color=color, alpha=alpha)

    current_stock = stock
    total_volume = 0.0
    method = "none"
    notes_parts = []
    final_mesh = None

    for i, machined in enumerate(machined_list):
        res = compute_residual_against_stock(current_stock, machined)
        method = res.get("method", method)
        vol = res.get("volume", 0.0)
        total_volume = vol  # last residual volume is the remaining stock
        notes_parts.append(f"body{i}:{method}")
        mesh = res.get("mesh")
        if mesh is not None:
            final_mesh = mesh
            current_stock = mesh
        # else keep previous current_stock for next iteration

    return {
        "mesh": final_mesh,
        "volume": total_volume,
        "method": method if len(machined_list) == 1 else f"multi_{method}",
        "residual_color": list(color) if color is not None else [1.0, 0.6, 0.1],
        "residual_alpha": float(alpha),
        "notes": "Multi-body residual: " + "; ".join(notes_parts),
        "machined_count": len(machined_list),
    }


def create_toolpath_from_part(part: Any, **kwargs) -> ToolpathJob:
    """Create a ToolpathJob from a Part (bbox of body or sketch)."""
    width = 50.0
    height = 30.0
    body = getattr(part, "body", None) or getattr(part, "get_body_mesh", lambda: None)()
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
    """Create a rough + finish pair; finish has rest_machining enabled."""
    # Ensure distinct tool numbers
    rough_kwargs = dict(kwargs)
    rough_kwargs.setdefault("tool_number", 1)
    finish_kwargs = dict(kwargs)
    finish_kwargs.setdefault("tool_number", 2)
    rough = ToolpathJob(
        width=width, height=height, depth=depth,
        tool_diameter=rough_tool_diameter,
        name=kwargs.get("name_prefix", "") + "Rough" if "name_prefix" in kwargs else "Rough",
        **{k: v for k, v in rough_kwargs.items() if k != "name_prefix"},
    )
    finish = ToolpathJob(
        width=width, height=height, depth=depth,
        tool_diameter=finish_tool_diameter,
        rest_machining=True,
        previous_tool_diameter=rough_tool_diameter,
        name=kwargs.get("name_prefix", "") + "Finish" if "name_prefix" in kwargs else "Finish",
        **{k: v for k, v in finish_kwargs.items() if k != "name_prefix"},
    )
    return rough, finish


class MultiSetupProgram:
    """Multi-setup NC program combining ToolpathJobs with work offsets and tool changes."""

    def __init__(self, jobs: Optional[List] = None, name: str = "MultiSetup", **kwargs):
        self.name = name
        self.metadata = kwargs.get("metadata", {})
        self.gcode = ""
        self.estimated_length = 0.0
        self.generated_at = None
        # Normalize input: list of ToolpathJob, or (job, offset), or (job, offset, comment), or dicts
        self.jobs: List[Dict[str, Any]] = []
        if not jobs:
            raise ToolpathValidationError("MultiSetupProgram requires at least one job")
        for item in jobs:
            if isinstance(item, ToolpathJob):
                self.jobs.append({"job": item, "work_offset": 1, "comment": ""})
            elif isinstance(item, (list, tuple)):
                job = item[0]
                offset = item[1] if len(item) > 1 else 1
                if not (1 <= int(offset) <= 9):
                    raise ToolpathValidationError(f"Invalid work_offset {offset}")
                comment = item[2] if len(item) > 2 else ""
                self.jobs.append({"job": job, "work_offset": int(offset), "comment": str(comment)})
            elif isinstance(item, dict):
                self.jobs.append(item)
        self.validate()

    @property
    def entries(self) -> List:
        """Compatibility: list of (job, offset) tuples."""
        return [(j["job"], j.get("work_offset", 1)) for j in self.jobs]

    @classmethod
    def from_dict(cls, data: dict) -> "MultiSetupProgram":
        jobs_in = data.get("jobs", [])
        items = []
        for j in jobs_in:
            job_data = j.get("job", {})
            job = ToolpathJob.from_dict(job_data) if isinstance(job_data, dict) else job_data
            items.append((job, j.get("work_offset", 1), j.get("comment", "")))
        prog = cls(items, name=data.get("name", "MultiSetup"))
        prog.gcode = data.get("gcode", "")
        prog.estimated_length = float(data.get("estimated_length", 0.0))
        prog.generated_at = data.get("generated_at")
        prog.metadata = data.get("metadata", {})
        return prog

    def validate(self) -> None:
        data = self.to_dict()
        # Embed job dicts for schema
        jobs_for_schema = []
        for j in self.jobs:
            job_obj = j["job"]
            job_dict = job_obj.to_dict() if isinstance(job_obj, ToolpathJob) else job_obj
            jobs_for_schema.append({
                "job": job_dict,
                "work_offset": j.get("work_offset", 1),
                "comment": j.get("comment", ""),
            })
        schema_data = {"name": self.name, "jobs": jobs_for_schema}
        if self.gcode:
            schema_data["gcode"] = self.gcode
        if self.estimated_length:
            schema_data["estimated_length"] = self.estimated_length
        if self.generated_at:
            schema_data["generated_at"] = self.generated_at
        if self.metadata:
            schema_data["metadata"] = self.metadata
        validate_multi_setup_data(schema_data)

    def to_dict(self) -> dict:
        jobs_out = []
        for j in self.jobs:
            job_obj = j["job"]
            job_dict = job_obj.to_dict() if isinstance(job_obj, ToolpathJob) else job_obj
            jobs_out.append({
                "job": job_dict,
                "work_offset": j.get("work_offset", 1),
                "comment": j.get("comment", ""),
            })
        data = {
            "name": self.name,
            "jobs": jobs_out,
            "metadata": self.metadata or {},
            "gcode": self.gcode or "",
            "estimated_length": self.estimated_length,
        }
        if self.generated_at:
            data["generated_at"] = self.generated_at
        return data

    def generate(self) -> str:
        """Generate combined G-code with tool changes and work offsets."""
        lines: List[str] = []
        lines.append("(PyModeler Multi-Setup Program)")
        lines.append(f"(Program: {self.name})")
        lines.append("G21")
        lines.append("G90")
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
            # Emit job name for visibility
            lines.append(f"({job.name})")
            # Work offset: G54 = 1, G55 = 2, ...
            g_offset = 53 + offset  # G54 for 1, etc.
            lines.append(f"G{g_offset}")
            if job.tool_number != prev_tool:
                lines.append("M05")
                lines.append(f"M06 T{job.tool_number}")
                lines.append(f"(tool change to T{job.tool_number})")
                lines.append(f"(T{job.tool_number} diam {job.tool_diameter:.2f})")
                lines.append(f"S{job.spindle_speed} M03")
                prev_tool = job.tool_number
            # Generate the job (it includes its own header; we take the body roughly)
            job_gcode = job.generate()
            # Strip the job's own program end and header duplicates roughly by taking path lines
            job_lines = [ln for ln in job_gcode.splitlines() if not ln.startswith("M30") and not ln.startswith("(PyModeler") and not ln.startswith("(Job:")]
            lines.extend(job_lines)
            total_len += job.estimated_length
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        self.estimated_length = total_len
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode
