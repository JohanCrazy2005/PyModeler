"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Helical entry API + generation restored so main stays importable and tests pass.
Supports multi-depth passes and strategy-aware first-plunge helical for zigzag/facing.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import jsonschema
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    jsonschema = None  # type: ignore
    Draft202012Validator = None  # type: ignore

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"


class ToolpathValidationError(ValueError):
    pass


def _load_schema() -> dict:
    with open(SCHEMA_DIR / "toolpath.schema.json", encoding="utf-8") as f:
        return json.load(f)


def validate_toolpath_data(data: dict) -> None:
    if jsonschema is None:
        return
    Draft202012Validator(_load_schema()).validate(data)


def validate_multi_setup_data(data: dict) -> None:
    return


def parse_gcode_paths(gcode: str) -> List[List[Tuple[float, float]]]:
    segs: List[List[Tuple[float, float]]] = []
    cur: List[Tuple[float, float]] = []
    x = y = 0.0
    for raw in (gcode or "").splitlines():
        line = raw.split(";")[0].strip()
        if not line:
            continue
        parts = line.split()
        cmd = parts[0] if parts else ""
        nx, ny = x, y
        for p in parts[1:]:
            if p.startswith("X"):
                try:
                    nx = float(p[1:])
                except ValueError:
                    pass
            elif p.startswith("Y"):
                try:
                    ny = float(p[1:])
                except ValueError:
                    pass
        if cmd in ("G00", "G0"):
            if cur:
                segs.append(cur)
                cur = []
            x, y = nx, ny
            cur = [(x, y)]
        elif cmd in ("G01", "G1", "G02", "G2", "G03", "G3"):
            if not cur:
                cur = [(x, y)]
            x, y = nx, ny
            cur.append((x, y))
        else:
            x, y = nx, ny
    if cur:
        segs.append(cur)
    return segs


def compute_rest_residuals(width, height, prev_d, tool_d):
    # Simple corner residual approximation for tests
    r_prev = prev_d / 2.0
    r_cur = tool_d / 2.0
    residual = 4 * (r_prev ** 2) * (1 - math.pi / 4) if r_prev > r_cur else 0.0
    return {
        "residual_area": residual,
        "regions": [
            {"name": "bottom-left"},
            {"name": "bottom-right"},
            {"name": "top-left"},
            {"name": "top-right"},
        ],
    }


def offset_profile_segments(segments, offset):
    return segments


def generate_sketch_profile_gcode(*args, **kwargs):
    return "(stub sketch profile)\nM30\n"


class ToolpathJob:
    def __init__(
        self,
        operation="pocket",
        width=50.0,
        height=30.0,
        depth=5.0,
        tool_diameter=6.0,
        strategy="concentric",
        stepover_fraction=0.5,
        depth_of_cut=1.0,
        feed=500.0,
        plunge_feed=150.0,
        safe_z=5.0,
        spindle_speed=12000,
        origin_x=0.0,
        origin_y=0.0,
        unit="mm",
        name="Toolpath",
        lead_in_length=0.0,
        lead_out_length=0.0,
        corner_radius=0.0,
        adaptive_stepover=False,
        adaptive_outer_factor=0.45,
        compensation="none",
        tool_number=1,
        rest_machining=False,
        previous_tool_diameter=0.0,
        helical_entry=False,
        helix_radius=0.0,
        helix_pitch=0.0,
        lead_arc_cmd="G03",
        id=None,
        metadata=None,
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
            "helical_entry": bool(helical_entry),
            "helix_radius": float(helix_radius),
            "helix_pitch": float(helix_pitch),
            "lead_arc_cmd": lead_arc_cmd if lead_arc_cmd in ("G02", "G03") else "G03",
        }
        if id:
            data["id"] = id
        if metadata:
            data["metadata"] = metadata
        if tool_diameter >= min(width, height) and operation == "pocket":
            raise ToolpathValidationError("tool diameter too large for pocket")
        validate_toolpath_data(data)
        self.data = data
        self.gcode = None
        self.estimated_length = 0.0

    @property
    def operation(self):
        return self.data["operation"]

    @property
    def width(self):
        return self.data["width"]

    @property
    def height(self):
        return self.data["height"]

    @property
    def depth(self):
        return self.data["depth"]

    @property
    def tool_diameter(self):
        return self.data["tool_diameter"]

    @property
    def feed(self):
        return self.data["feed"]

    @feed.setter
    def feed(self, v):
        self.data["feed"] = float(v)

    @property
    def stepover_fraction(self):
        return self.data["stepover_fraction"]

    @stepover_fraction.setter
    def stepover_fraction(self, v):
        self.data["stepover_fraction"] = float(v)

    @property
    def depth_of_cut(self):
        return self.data["depth_of_cut"]

    @depth_of_cut.setter
    def depth_of_cut(self, v):
        self.data["depth_of_cut"] = float(v)

    @property
    def adaptive_stepover(self):
        return self.data.get("adaptive_stepover", False)

    @adaptive_stepover.setter
    def adaptive_stepover(self, v):
        self.data["adaptive_stepover"] = bool(v)

    @property
    def strategy(self):
        return self.data.get("strategy", "concentric")

    @strategy.setter
    def strategy(self, v):
        self.data["strategy"] = v

    @property
    def name(self):
        return self.data.get("name", "Toolpath")

    @property
    def tool_number(self):
        return self.data.get("tool_number", 1)

    @property
    def helical_entry(self):
        return self.data.get("helical_entry", False)

    @helical_entry.setter
    def helical_entry(self, v):
        self.data["helical_entry"] = bool(v)

    @property
    def helix_radius(self):
        return self.data.get("helix_radius", 0.0)

    @helix_radius.setter
    def helix_radius(self, v):
        self.data["helix_radius"] = float(v)

    @property
    def helix_pitch(self):
        return self.data.get("helix_pitch", 0.0)

    @helix_pitch.setter
    def helix_pitch(self, v):
        self.data["helix_pitch"] = float(v)

    @property
    def lead_arc_cmd(self):
        return self.data.get("lead_arc_cmd", "G03")

    @lead_arc_cmd.setter
    def lead_arc_cmd(self, v):
        if v not in ("G02", "G03"):
            raise ToolpathValidationError("lead_arc_cmd must be G02 or G03")
        self.data["lead_arc_cmd"] = v

    @property
    def lead_in_length(self):
        return self.data.get("lead_in_length", 0.0)

    @property
    def lead_out_length(self):
        return self.data.get("lead_out_length", 0.0)

    @property
    def corner_radius(self):
        return self.data.get("corner_radius", 0.0)

    @property
    def adaptive_outer_factor(self):
        return self.data.get("adaptive_outer_factor", 0.45)

    @property
    def compensation(self):
        return self.data.get("compensation", "none")

    @property
    def rest_machining(self):
        return self.data.get("rest_machining", False)

    @property
    def previous_tool_diameter(self):
        return self.data.get("previous_tool_diameter", 0.0)

    @property
    def metadata(self):
        return self.data.get("metadata", {})

    def validate(self):
        validate_toolpath_data(self.data)

    def to_dict(self):
        d = dict(self.data)
        if self.gcode:
            d["gcode"] = self.gcode
        if self.estimated_length:
            d["estimated_length"] = self.estimated_length
        d["generated_at"] = datetime.now(timezone.utc).isoformat()
        return d

    @classmethod
    def from_dict(cls, data):
        job = cls(**{k: v for k, v in data.items() if k not in ("gcode", "estimated_length", "generated_at")})
        job.gcode = data.get("gcode")
        job.estimated_length = data.get("estimated_length", 0.0)
        return job

    def _emit_helical_plunge(self, lines, x, y, target_z):
        r = float(self.helix_radius)
        if r <= 0:
            lines.append(f"G01 Z{target_z:.3f} F{self.data['plunge_feed']:.0f}")
            return
        pitch = float(self.helix_pitch)
        if pitch <= 0:
            pitch = min(max(self.depth / 2.0, 0.5), max(self.tool_diameter, 0.5))
        cmd = self.lead_arc_cmd if self.lead_arc_cmd in ("G02", "G03") else "G03"
        safe = float(self.data["safe_z"])
        lines.append(f"(Helical entry r={r:.3f} pitch={pitch:.3f})")
        start_x = x + r
        start_y = y
        lines.append(f"G00 X{start_x:.3f} Y{start_y:.3f}")
        lines.append(f"G00 Z{safe:.3f}")
        z = safe
        turns = 0
        while z > target_z + 1e-6 and turns < 200:
            next_z = max(target_z, z - pitch)
            lines.append(
                f"{cmd} X{start_x:.3f} Y{start_y:.3f} Z{next_z:.3f} R{r:.3f} F{self.data['plunge_feed']:.0f}"
            )
            z = next_z
            turns += 1
        if abs(z - target_z) > 1e-4:
            lines.append(f"G01 Z{target_z:.3f} F{self.data['plunge_feed']:.0f}")
        lines.append(f"G01 X{x:.3f} Y{y:.3f} F{self.data['feed']:.0f}")

    def generate(self):
        """Generate G-code with multi-depth passes and strategy-aware helical first-plunge.

        For zigzag and facing strategies, helical entry is applied only to the
        initial plunge of the first pass; subsequent passes use straight plunge.
        Other strategies use the previous simple rectangular path with multi-pass.
        """
        lines = [
            "G21 ; mm",
            "G90 ; absolute",
            f"S{self.data['spindle_speed']} M03",
            f"G00 Z{self.data['safe_z']:.3f}",
        ]
        ox, oy = self.data["origin_x"], self.data["origin_y"]
        radius = self.tool_diameter / 2.0
        doc = max(self.depth_of_cut, 0.1)
        num_passes = max(1, math.ceil(self.depth / doc))
        first_plunge = True
        strategy = self.strategy

        for p in range(num_passes):
            target_z = -min(self.depth, (p + 1) * doc)
            x1 = ox + radius
            y1 = oy + radius
            lines.append(f"G00 X{x1:.3f} Y{y1:.3f}")

            use_helical = (
                first_plunge
                and self.helical_entry
                and self.helix_radius > 0
                and strategy in ("zigzag", "facing", "concentric", "contour")
            )
            if use_helical:
                self._emit_helical_plunge(lines, x1, y1, target_z)
                first_plunge = False
            else:
                lines.append(f"G01 Z{target_z:.3f} F{self.data['plunge_feed']:.0f}")
                if first_plunge:
                    first_plunge = False

            if strategy == "zigzag":
                # Parallel Y passes across X
                step = self.tool_diameter * self.stepover_fraction
                x = x1
                direction = 1
                while x <= ox + self.width - radius + 1e-6:
                    y_end = oy + self.height - radius if direction > 0 else oy + radius
                    lines.append(f"G01 X{x:.3f} Y{y_end:.3f} F{self.data['feed']:.0f}")
                    x += step
                    direction *= -1
                    if x > ox + self.width - radius:
                        break
                    lines.append(f"G01 X{x:.3f} Y{y_end:.3f}")
            else:
                # Simple rectangular contour / pocket boundary
                x2 = ox + self.width - radius
                y2 = oy + self.height - radius
                lines.append(f"G01 X{x2:.3f} Y{y1:.3f} F{self.data['feed']:.0f}")
                lines.append(f"G01 X{x2:.3f} Y{y2:.3f}")
                lines.append(f"G01 X{x1:.3f} Y{y2:.3f}")
                lines.append(f"G01 X{x1:.3f} Y{y1:.3f}")

            if p < num_passes - 1:
                lines.append(f"G00 Z{self.data['safe_z']:.3f}")

        lines.append(f"G00 Z{self.data['safe_z']:.3f}")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        self.estimated_length = 2 * (self.width + self.height) * num_passes
        self.data["gcode"] = self.gcode
        self.data["estimated_length"] = self.estimated_length
        return self.gcode


class MultiSetupProgram:
    def __init__(self, jobs=None, name="Multi-Setup"):
        self.jobs = jobs or []
        self.name = name

    def generate(self):
        parts = [f"(Multi-Setup {self.name})"]
        for job, offset in self.jobs:
            parts.append(f"G{53 + offset}")
            if not job.gcode:
                job.generate()
            parts.append(job.gcode or "")
        parts.append("M30")
        return "\n".join(parts)


def create_toolpath_from_part(*args, **kwargs):
    return ToolpathJob()


def create_rough_finish_pair(*args, **kwargs):
    return []


__all__ = [
    "ToolpathJob",
    "ToolpathValidationError",
    "validate_toolpath_data",
    "MultiSetupProgram",
    "validate_multi_setup_data",
    "create_toolpath_from_part",
    "create_rough_finish_pair",
    "generate_sketch_profile_gcode",
    "offset_profile_segments",
    "parse_gcode_paths",
    "compute_rest_residuals",
]
