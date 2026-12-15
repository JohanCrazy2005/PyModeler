"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Generates simple 2.5D pocket/contour G-code with origin offsets, coolant, helical entry stubs, etc.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import jsonschema
from jsonschema import Draft202012Validator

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
        """
        inset = self.tool_diameter / 2.0
        x0 = self.origin_x + inset
        y0 = self.origin_y + inset
        x1 = self.origin_x + self.width - inset
        y1 = self.origin_y + self.height - inset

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
        # Start at bottom-left inset corner (matches origin test expectations)
        lines.append(f"G00 X{x0:.3f} Y{y0:.3f}")

        if self.helical_entry and self.helix_radius > 0:
            lines.append("(Helical entry)")
            # Simple helical approximation: several G03 arcs dropping in Z
            pitch = self.helix_pitch if self.helix_pitch > 0 else max(self.depth / 3.0, self.tool_diameter * 0.5)
            revs = max(1, int(self.depth / pitch))
            z_step = self.depth / revs
            cx = x0 + self.helix_radius
            cy = y0
            for i in range(revs):
                z = -z_step * (i + 1)
                lines.append(f"{self.lead_arc_cmd} X{x0:.3f} Y{y0:.3f} I{self.helix_radius:.3f} J0 Z{z:.3f} F{self.plunge_feed:.0f}")
        else:
            lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed:.0f}")

        # Simple rectangular pocket path (concentric-style single pass for stub)
        lines.append(f"G01 X{x1:.3f} Y{y0:.3f} F{self.feed:.0f}")
        lines.append(f"G01 X{x1:.3f} Y{y1:.3f}")
        lines.append(f"G01 X{x0:.3f} Y{y1:.3f}")
        lines.append(f"G01 X{x0:.3f} Y{y0:.3f}")

        lines.append(f"G00 Z{self.safe_z:.3f}")
        if self.coolant != "none":
            lines.append("M09")
        lines.append("M05")
        lines.append("M30")

        self.gcode = "\n".join(lines) + "\n"
        # Rough length estimate
        perimeter = 2 * (self.width + self.height - 2 * inset)
        self.estimated_length = perimeter + self.depth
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


def create_toolpath_from_part(*args: Any, **kwargs: Any) -> ToolpathJob:
    """Stub factory: returns a default ToolpathJob (real stock-driven version later)."""
    return ToolpathJob(**kwargs)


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
