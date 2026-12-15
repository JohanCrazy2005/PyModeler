"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Generates simple 2.5D pocket/contour G-code with origin offsets, coolant, helical entry stubs, etc.
Includes stock-driven factories, facing overshoot, adaptive stepover estimates, and rest-machining residuals.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import jsonschema
from jsonschema import Draft202012Validator

from .mesh import Mesh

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
        # Accept extra kwargs for forward compat
        for k, v in kwargs.items():
            if not hasattr(self, k):
                setattr(self, k, v)
        # Validate immediately so out-of-range adaptive factors etc. raise
        self.validate()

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
        }
        if self.gcode:
            data["gcode"] = self.gcode
        if self.estimated_length:
            data["estimated_length"] = self.estimated_length
        if self.generated_at:
            data["generated_at"] = self.generated_at
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_toolpath_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "ToolpathJob":
        validate_toolpath_data(data)
        return cls(**data)

    def generate(self) -> str:
        """Generate simple G-code for a rectangular pocket or contour.

        Applies origin_x / origin_y offsets to all XY coordinates.
        Includes coolant, spindle, tool number, optional helical entry comment + arcs.
        Facing strategies overshoot the stock edges. Adaptive stepover increases
        estimated path length (denser outer passes). Rest machining emits residual
        corner squares instead of the full pocket when previous tool is larger.
        """
        inset = self.tool_diameter / 2.0
        # Facing overshoots by a full tool diameter so the cutter clears the edge (negative X when origin=0)
        overshoot = self.tool_diameter if self.strategy == "facing" else 0.0
        x0 = self.origin_x + inset - overshoot
        y0 = self.origin_y + inset - overshoot
        x1 = self.origin_x + self.width - inset + overshoot
        y1 = self.origin_y + self.height - inset + overshoot

        lines: List[str] = []
        lines.append("G21 ; mm")
        lines.append("G90 ; absolute")
        lines.append(f"T{self.tool_number} M06")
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

        # Rest machining path (residual corners only)
        if self.rest_machining:
            res = compute_rest_residuals(
                self.width, self.height, self.previous_tool_diameter, self.tool_diameter
            )
            if res["residual_area"] <= 0:
                lines.append("(No residual material)")
                lines.append(f"G00 Z{self.safe_z:.3f}")
                if self.coolant != "none":
                    lines.append("M09")
                lines.append("M05")
                lines.append("M30")
                self.gcode = "\n".join(lines) + "\n"
                self.estimated_length = 0.1
                self.generated_at = datetime.now(timezone.utc).isoformat()
                return self.gcode
            lines.append("(Rest residual corners)")
            side = max(res["corner_side"] - self.tool_diameter / 2.0, 0.5)
            # Four small residual squares
            corners = [
                (self.origin_x, self.origin_y, "bottom-left"),
                (self.origin_x + self.width - side, self.origin_y, "bottom-right"),
                (self.origin_x + self.width - side, self.origin_y + self.height - side, "top-right"),
                (self.origin_x, self.origin_y + self.height - side, "top-left"),
            ]
            for cx, cy, name in corners:
                lines.append(f"(Rest region {name})")
                lines.append(f"G00 X{cx:.3f} Y{cy:.3f}")
                lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed:.0f}")
                lines.append(f"G01 X{cx + side:.3f} Y{cy:.3f} F{self.feed:.0f}")
                lines.append(f"G01 X{cx + side:.3f} Y{cy + side:.3f}")
                lines.append(f"G01 X{cx:.3f} Y{cy + side:.3f}")
                lines.append(f"G01 X{cx:.3f} Y{cy:.3f}")
                lines.append(f"G00 Z{self.safe_z:.3f}")
            if self.coolant != "none":
                lines.append("M09")
            lines.append("M05")
            lines.append("M30")
            self.gcode = "\n".join(lines) + "\n"
            # Small residual path length
            self.estimated_length = 4 * (4 * side + self.depth)
            self.generated_at = datetime.now(timezone.utc).isoformat()
            return self.gcode

        # Normal path
        lines.append(f"G00 X{x0:.3f} Y{y0:.3f}")

        if self.helical_entry and self.helix_radius > 0:
            lines.append("(Helical entry)")
            pitch = self.helix_pitch if self.helix_pitch > 0 else max(self.depth / 3.0, self.tool_diameter * 0.5)
            revs = max(1, int(self.depth / pitch))
            z_step = self.depth / revs
            for i in range(revs):
                z = -z_step * (i + 1)
                lines.append(
                    f"{self.lead_arc_cmd} X{x0:.3f} Y{y0:.3f} I{self.helix_radius:.3f} J0 Z{z:.3f} F{self.plunge_feed:.0f}"
                )
        else:
            lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed:.0f}")

        # Simple rectangular pocket path (concentric-style single pass for stub)
        # Adaptive adds a couple of extra outer passes for denser coverage
        passes = 1
        if self.adaptive_stepover:
            passes = 2  # denser outer
        for p in range(passes):
            shrink = p * (self.tool_diameter * self.stepover_fraction * 0.5)
            px0 = x0 + shrink
            py0 = y0 + shrink
            px1 = x1 - shrink
            py1 = y1 - shrink
            if px1 <= px0 or py1 <= py0:
                break
            lines.append(f"G01 X{px1:.3f} Y{py0:.3f} F{self.feed:.0f}")
            lines.append(f"G01 X{px1:.3f} Y{py1:.3f}")
            lines.append(f"G01 X{px0:.3f} Y{py1:.3f}")
            lines.append(f"G01 X{px0:.3f} Y{py0:.3f}")

        lines.append(f"G00 Z{self.safe_z:.3f}")
        if self.coolant != "none":
            lines.append("M09")
        lines.append("M05")
        lines.append("M30")

        self.gcode = "\n".join(lines) + "\n"
        # Rough length estimate – adaptive is denser so longer
        perimeter = 2 * (self.width + self.height - 2 * inset)
        base_len = perimeter + self.depth
        if self.adaptive_stepover:
            base_len *= 1.4 + (1.0 - self.adaptive_outer_factor) * 0.5
        if self.strategy == "facing":
            base_len *= 1.15  # overshoot adds a bit
        self.estimated_length = max(base_len, 1.0)
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode


class MultiSetupProgram:
    """Simple multi-setup container (work offsets G54-G62)."""

    def __init__(self, jobs: Optional[List[ToolpathJob]] = None, name: str = "MultiSetup", **kwargs: Any):
        self.name = name
        self.jobs = jobs or []
        self.gcode = ""

    def generate(self) -> str:
        parts = []
        for i, job in enumerate(self.jobs):
            offset = f"G{54 + i}" if i < 9 else "G54"
            parts.append(f"({offset} setup {i})")
            parts.append(offset)
            if not job.gcode:
                job.generate()
            parts.append(job.gcode)
        self.gcode = "\n".join(parts)
        return self.gcode

    def to_dict(self) -> dict:
        return {"name": self.name, "jobs": [j.to_dict() for j in self.jobs]}

    @classmethod
    def from_dict(cls, data: dict) -> "MultiSetupProgram":
        jobs = [ToolpathJob.from_dict(j) for j in data.get("jobs", [])]
        return cls(jobs=jobs, name=data.get("name", "MultiSetup"))


def _bbox_from_part(part: Any) -> Tuple[float, float, float]:
    """Derive width, height, depth from feature history / sketches. Returns (0,0,0) if none."""
    width = height = depth = 0.0
    sketches = getattr(part, "sketches", {}) or {}
    history = getattr(part, "feature_history", None)
    features = getattr(history, "features", []) if history else []

    # Collect sketch bboxes
    xs, ys = [], []
    for sk in sketches.values():
        for ent in getattr(sk, "entities", []) or []:
            if ent.get("type") == "point":
                xs.append(float(ent.get("x", 0)))
                ys.append(float(ent.get("y", 0)))
    if xs and ys:
        width = max(xs) - min(xs)
        height = max(ys) - min(ys)

    # Depth from extrudes
    for feat in features:
        if isinstance(feat, dict) and feat.get("type") == "extrude":
            try:
                d = float(feat.get("distance", 0))
                if d > depth:
                    depth = d
            except (TypeError, ValueError):
                pass

    return width, height, depth


def create_toolpath_from_part(
    part: Any,
    tool_diameter: float = 6.0,
    strategy: str = "concentric",
    stock_margin: float = 0.0,
    material_store: Any = None,
    **kwargs: Any,
) -> ToolpathJob:
    """Create a ToolpathJob sized to the Part's stock or feature bbox.

    Prefers explicit material width/length/thickness (dict or resolved by name via material_store).
    Falls back to bounding box of sketches + extrude distances.
    Adds stock_margin to width and height.
    Raises ToolpathValidationError if no usable geometry is found.
    """
    width = height = depth = 0.0
    mat = getattr(part, "material", None)

    if isinstance(mat, dict):
        width = float(mat.get("width") or mat.get("length") or 0)
        height = float(mat.get("length") or mat.get("width") or 0)
        depth = float(mat.get("thickness") or mat.get("depth") or 0)
    elif isinstance(mat, str) and material_store is not None:
        resolved = material_store.get(mat) if hasattr(material_store, "get") else None
        if resolved:
            width = float(resolved.get("width") or resolved.get("length") or 0)
            height = float(resolved.get("length") or resolved.get("width") or 0)
            depth = float(resolved.get("thickness") or resolved.get("depth") or 0)

    if width <= 0 or height <= 0 or depth <= 0:
        bw, bh, bd = _bbox_from_part(part)
        if width <= 0:
            width = bw
        if height <= 0:
            height = bh
        if depth <= 0:
            depth = bd

    if width <= 0 or height <= 0 or depth <= 0:
        raise ToolpathValidationError("No usable geometry or material stock found on Part")

    width += 2.0 * float(stock_margin)
    height += 2.0 * float(stock_margin)

    meta = {
        "source_part_id": getattr(part, "id", None),
        "stock_driven": True,
    }
    extra_meta = kwargs.pop("metadata", {})
    meta.update(extra_meta)

    return ToolpathJob(
        width=width,
        height=height,
        depth=depth,
        tool_diameter=tool_diameter,
        strategy=strategy,
        metadata=meta,
        **kwargs,
    )


def compute_rest_residuals(
    width: float,
    height: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> dict:
    """Compute residual corner regions left by a larger previous tool.

    corner_side is previous_tool_diameter / 2.
    residual_area is positive only when previous > current.
    """
    prev = float(previous_tool_diameter)
    curr = float(current_tool_diameter)
    if prev <= curr or prev <= 0:
        return {
            "residual_area": 0.0,
            "regions": [],
            "corner_side": 0.0,
            "notes": "No residual",
        }
    corner_side = prev / 2.0
    # Approximate residual as 4 corner squares of side (prev - curr)/2
    side = max((prev - curr) / 2.0, 0.0)
    area = 4.0 * side * side
    regions = [
        {"name": "bottom-left", "x": 0.0, "y": 0.0, "side": side},
        {"name": "bottom-right", "x": width - side, "y": 0.0, "side": side},
        {"name": "top-right", "x": width - side, "y": height - side, "side": side},
        {"name": "top-left", "x": 0.0, "y": height - side, "side": side},
    ]
    return {
        "residual_area": area,
        "regions": regions,
        "corner_side": corner_side,
        "notes": f"Residuals from Ø{prev:.2f} previous tool",
    }


def create_rough_finish_pair(
    width: float,
    height: float,
    depth: float,
    rough_tool_diameter: float,
    finish_tool_diameter: float,
    **kwargs: Any,
) -> Tuple[ToolpathJob, ToolpathJob]:
    """Create a rough + finish pair; finish has rest_machining enabled."""
    rough = ToolpathJob(
        width=width,
        height=height,
        depth=depth,
        tool_diameter=rough_tool_diameter,
        name="Rough",
        **kwargs,
    )
    finish = ToolpathJob(
        width=width,
        height=height,
        depth=depth,
        tool_diameter=finish_tool_diameter,
        rest_machining=True,
        previous_tool_diameter=rough_tool_diameter,
        name="Finish",
        **kwargs,
    )
    return rough, finish


def compute_residual_mesh(
    width: float,
    height: float,
    depth: float,
    previous_tool_diameter: float,
    current_tool_diameter: float,
) -> dict:
    """Build a simple pure-Python mesh of four residual corner prisms."""
    res = compute_rest_residuals(width, height, previous_tool_diameter, current_tool_diameter)
    if res["residual_area"] <= 0:
        return {
            "mesh": None,
            "method": "none",
            "residual_area": 0.0,
            "notes": "No residual",
            "volume_estimate": 0.0,
        }
    side = max((previous_tool_diameter - current_tool_diameter) / 2.0, 0.1)
    # Four boxes at corners
    verts: List[List[float]] = []
    faces: List[List[int]] = []
    base = 0
    corners = [
        (0.0, 0.0),
        (width - side, 0.0),
        (width - side, height - side),
        (0.0, height - side),
    ]
    for ox, oy in corners:
        # 8 verts of a box
        for z in (0.0, depth):
            for dx, dy in ((0, 0), (side, 0), (side, side), (0, side)):
                verts.append([ox + dx, oy + dy, z])
        # 6 faces (quads)
        b = base
        faces.extend([
            [b, b+1, b+2, b+3],          # bottom
            [b+4, b+7, b+6, b+5],        # top
            [b, b+4, b+5, b+1],          # front
            [b+1, b+5, b+6, b+2],        # right
            [b+2, b+6, b+7, b+3],        # back
            [b+3, b+7, b+4, b],          # left
        ])
        base += 8
    mesh = Mesh(vertices=verts, faces=faces, name="ResidualCorners")
    return {
        "mesh": mesh,
        "method": "pure_prisms",
        "residual_area": res["residual_area"],
        "notes": "Four residual corner prisms",
        "volume_estimate": res["residual_area"] * float(depth),
    }


def parse_gcode_paths(gcode: str) -> List[List[tuple]]:
    """Minimal G-code path parser for preview (extracts XY segments)."""
    segments: List[List[tuple]] = []
    current: List[tuple] = []
    x = y = 0.0
    for raw in gcode.splitlines():
        line = raw.strip().upper()
        if not line or line.startswith("(") or line.startswith(";"):
            continue
        tokens = line.split()
        cmd = None
        nx, ny = x, y
        for tok in tokens:
            if tok.startswith("G"):
                cmd = tok
            elif tok.startswith("X"):
                try:
                    nx = float(tok[1:])
                except ValueError:
                    pass
            elif tok.startswith("Y"):
                try:
                    ny = float(tok[1:])
                except ValueError:
                    pass
        if cmd in ("G00", "G0", "G01", "G1") and (nx != x or ny != y):
            if cmd in ("G00", "G0") and current:
                segments.append(current)
                current = []
            current.append((nx, ny))
            x, y = nx, ny
    if current:
        segments.append(current)
    return segments
