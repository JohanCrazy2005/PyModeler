"""CAM toolpath generation: ToolpathJob + MultiSetupProgram.

Pure-Python 2D rectangular pocket / contour strategies with G-code emission.
Schema-validated. Supports basic strategies and multi-setup with tool changes.
"""
from __future__ import annotations

import json
import math
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import jsonschema

from .part import Part

_SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "toolpath.schema.json"
_MULTI_SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "multi_setup.schema.json"

with open(_SCHEMA_PATH) as f:
    _TOOLPATH_SCHEMA = json.load(f)
with open(_MULTI_SCHEMA_PATH) as f:
    _MULTI_SCHEMA = json.load(f)


class ToolpathValidationError(ValueError):
    """Raised when toolpath data fails schema or semantic validation."""


def validate_toolpath_data(data: Dict[str, Any]) -> None:
    try:
        jsonschema.validate(data, _TOOLPATH_SCHEMA)
    except jsonschema.ValidationError as e:
        raise ToolpathValidationError(str(e)) from e


def validate_multi_setup_data(data: Dict[str, Any]) -> None:
    try:
        jsonschema.validate(data, _MULTI_SCHEMA)
    except jsonschema.ValidationError as e:
        raise ToolpathValidationError(str(e)) from e


class ToolpathJob:
    """Schema-validated 2D rectangular pocket or contour toolpath."""

    def __init__(
        self,
        operation: str,
        width: float,
        height: float,
        depth: float,
        tool_diameter: float,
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
        id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        gcode: Optional[str] = None,
        estimated_length: Optional[float] = None,
        generated_at: Optional[str] = None,
    ) -> None:
        self.id = id or str(uuid.uuid4())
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
        self.metadata = metadata or {}
        self.gcode = gcode
        self.estimated_length = estimated_length or 0.0
        self.generated_at = generated_at

        self.validate()

    def validate(self) -> None:
        data = self.to_dict()
        validate_toolpath_data(data)

    def to_dict(self) -> Dict[str, Any]:
        return {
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
            "metadata": self.metadata,
            "gcode": self.gcode,
            "estimated_length": self.estimated_length,
            "generated_at": self.generated_at,
        }

    def generate(self) -> str:
        """Generate simple rectangular path G-code."""
        lines = [
            f"( {self.name} )",
            "G21 G90 G17",
            f"T{self.tool_number} M06",
            f"S{self.spindle_speed} M03",
            f"G00 Z{self.safe_z:.3f}",
            f"G00 X{self.origin_x:.3f} Y{self.origin_y:.3f}",
            f"G01 Z{-self.depth:.3f} F{self.plunge_feed:.0f}",
        ]
        # Simple rectangle path
        w, h = self.width, self.height
        ox, oy = self.origin_x, self.origin_y
        path = [
            (ox, oy),
            (ox + w, oy),
            (ox + w, oy + h),
            (ox, oy + h),
            (ox, oy),
        ]
        for x, y in path[1:]:
            lines.append(f"G01 X{x:.3f} Y{y:.3f} F{self.feed:.0f}")
        lines.append(f"G00 Z{self.safe_z:.3f}")
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        self.estimated_length = 2 * (w + h) + self.depth
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode


class MultiSetupProgram:
    """Combine several ToolpathJobs into one program with tool changes."""

    def __init__(
        self,
        jobs: Sequence[Tuple[ToolpathJob, int, str]],
        name: str = "MultiSetup",
    ) -> None:
        self.name = name
        self.jobs = list(jobs)  # (job, work_offset, label)
        self.gcode = ""
        self.estimated_length = 0.0

    def generate(self) -> str:
        lines = [f"( {self.name} )", "G21 G90 G17"]
        current_tool = None
        for job, offset, label in self.jobs:
            if job.tool_number != current_tool:
                if current_tool is not None:
                    lines.append("M05")
                lines.append(f"T{job.tool_number} M06")
                lines.append(f"S{job.spindle_speed} M03")
                current_tool = job.tool_number
            lines.append(f"( {label} WCS G{53 + offset} )")
            # Embed the job's path roughly
            job.generate()
            # Skip header of job gcode and append body
            for line in job.gcode.splitlines():
                if line.startswith("(") or line.startswith("G21") or line.startswith("T") or line.startswith("S") or line.startswith("M30"):
                    continue
                lines.append(line)
            self.estimated_length += job.estimated_length
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        return self.gcode


def create_rough_finish_pair(
    width: float,
    height: float,
    depth: float,
    rough_tool: float = 8.0,
    finish_tool: float = 6.0,
    name_prefix: str = "Part",
) -> Tuple[ToolpathJob, ToolpathJob]:
    """Create a rough + finish pair of ToolpathJobs."""
    rough = ToolpathJob(
        operation="pocket",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=rough_tool,
        strategy="concentric",
        tool_number=1,
        name=f"{name_prefix} Rough",
    )
    finish = ToolpathJob(
        operation="contour",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=finish_tool,
        strategy="concentric",
        tool_number=2,
        name=f"{name_prefix} Finish",
    )
    return rough, finish


def create_toolpath_from_part(part: Part, **kwargs) -> ToolpathJob:
    """Stub: create a ToolpathJob from a Part's bounding box if available."""
    # Fallback dimensions
    width = kwargs.get("width", 50.0)
    height = kwargs.get("height", 30.0)
    depth = kwargs.get("depth", 5.0)
    return ToolpathJob(
        operation=kwargs.get("operation", "pocket"),
        width=width,
        height=height,
        depth=depth,
        tool_diameter=kwargs.get("tool_diameter", 6.0),
        name=getattr(part, "name", "Part") + " Toolpath",
        **{k: v for k, v in kwargs.items() if k not in ("width", "height", "depth", "operation", "tool_diameter")},
    )


def parse_gcode_paths(gcode: str) -> List[List[Tuple[float, float]]]:
    """Extract simple XY segments from G-code for preview."""
    segments: List[List[Tuple[float, float]]] = []
    current: List[Tuple[float, float]] = []
    for line in gcode.splitlines():
        line = line.strip().upper()
        if not line or line.startswith("("):
            continue
        if line.startswith("G00") or line.startswith("G01"):
            x = y = None
            for token in line.split():
                if token.startswith("X"):
                    x = float(token[1:])
                elif token.startswith("Y"):
                    y = float(token[1:])
            if x is not None and y is not None:
                current.append((x, y))
            elif current:
                segments.append(current)
                current = []
        elif current and (line.startswith("G02") or line.startswith("G03") or line.startswith("M")):
            segments.append(current)
            current = []
    if current:
        segments.append(current)
    return segments
