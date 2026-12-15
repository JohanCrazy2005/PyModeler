"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Supports basic 2.5D pocket/contour generation, helical first-plunge option,
stock-driven creation from Part, rough/finish pairs, and multi-setup programs.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import jsonschema
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    jsonschema = None  # type: ignore
    Draft202012Validator = None  # type: ignore

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"


class ToolpathValidationError(ValueError):
    """Raised when toolpath data fails schema or semantic validation."""


def _load_schema(name: str = "toolpath.schema.json") -> dict:
    with open(SCHEMA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def validate_toolpath_data(data: dict) -> None:
    if jsonschema is None:
        return
    try:
        Draft202012Validator(_load_schema("toolpath.schema.json")).validate(data)
    except Exception as e:
        raise ToolpathValidationError(str(e)) from e


def validate_multi_setup_data(data: dict) -> None:
    if jsonschema is None:
        return
    try:
        Draft202012Validator(_load_schema("multi_setup.schema.json")).validate(data)
    except Exception as e:
        raise ToolpathValidationError(str(e)) from e


class ToolpathJob:
    """Simple 2.5D rectangular pocket or contour toolpath."""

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
        tool_number: int = 1,
        coolant: str = "none",
        coolant_dwell: float = 0.0,
        name: str = "Toolpath",
        helical_entry: bool = False,
        helical_radius: float = 2.0,
        helical_pitch: float = 1.0,
        compensation: str = "none",
        rest_machining: bool = False,
        previous_tool_diameter: Optional[float] = None,
        metadata: Optional[dict] = None,
        id_: Optional[str] = None,
        gcode: str = "",
        estimated_length: float = 0.0,
    ):
        if tool_diameter >= min(width, height):
            raise ToolpathValidationError("Tool diameter too large for feature")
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
        self.tool_number = int(tool_number)
        self.coolant = str(coolant or "none")
        self.coolant_dwell = float(coolant_dwell or 0.0)
        self.name = name
        self.helical_entry = helical_entry
        self.helical_radius = float(helical_radius)
        self.helical_pitch = float(helical_pitch)
        self.compensation = compensation
        self.rest_machining = rest_machining
        self.previous_tool_diameter = previous_tool_diameter
        self.metadata = metadata or {}
        self.id = id_ or f"tp_{hex(id(self))}"
        self.gcode = gcode
        self.estimated_length = estimated_length
        # Alias attributes for UI / legacy tests
        self.adaptive_stepover = False
        self.lead_arc_cmd = "G03"
        self.validate()

    @property
    def helix_radius(self) -> float:
        return self.helical_radius

    @helix_radius.setter
    def helix_radius(self, value: float) -> None:
        self.helical_radius = float(value)

    @property
    def helix_pitch(self) -> float:
        return self.helical_pitch

    @helix_pitch.setter
    def helix_pitch(self, value: float) -> None:
        self.helical_pitch = float(value)

    def to_dict(self) -> dict:
        data: Dict[str, Any] = {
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
            "tool_number": self.tool_number,
            "coolant": self.coolant,
            "coolant_dwell": self.coolant_dwell,
            "name": self.name,
            "helical_entry": self.helical_entry,
            "helix_radius": self.helical_radius,
            "helix_pitch": self.helical_pitch,
            "compensation": self.compensation,
            "rest_machining": self.rest_machining,
            "id": self.id,
            "gcode": self.gcode,
            "estimated_length": self.estimated_length,
        }
        if self.previous_tool_diameter is not None:
            data["previous_tool_diameter"] = self.previous_tool_diameter
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def validate(self) -> None:
        validate_toolpath_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "ToolpathJob":
        validate_toolpath_data(data)
        return cls(
            operation=data.get("operation", "pocket"),
            width=data.get("width", 50),
            height=data.get("height", 30),
            depth=data.get("depth", 5),
            tool_diameter=data.get("tool_diameter", 6),
            strategy=data.get("strategy", "concentric"),
            stepover_fraction=data.get("stepover_fraction", 0.5),
            depth_of_cut=data.get("depth_of_cut", 1.0),
            feed=data.get("feed", 500),
            plunge_feed=data.get("plunge_feed", 150),
            safe_z=data.get("safe_z", 5),
            spindle_speed=data.get("spindle_speed", 12000),
            tool_number=data.get("tool_number", 1),
            coolant=data.get("coolant", "none"),
            coolant_dwell=data.get("coolant_dwell", 0.0),
            name=data.get("name", "Toolpath"),
            helical_entry=data.get("helical_entry", False),
            helical_radius=data.get("helix_radius", data.get("helical_radius", 2.0)),
            helical_pitch=data.get("helix_pitch", data.get("helical_pitch", 1.0)),
            compensation=data.get("compensation", "none"),
            rest_machining=data.get("rest_machining", False),
            previous_tool_diameter=data.get("previous_tool_diameter"),
            metadata=data.get("metadata"),
            id_=data.get("id"),
            gcode=data.get("gcode", ""),
            estimated_length=data.get("estimated_length", 0.0),
        )

    def generate(self) -> None:
        """Emit simple G-code for the rectangular feature."""
        lines = ["G21", "G90", "G17", "S%d" % int(self.spindle_speed), "M03", "T%d" % int(self.tool_number)]
        if self.coolant == "flood":
            lines.append("M08")
        elif self.coolant == "mist":
            lines.append("M07")
        if self.coolant in ("flood", "mist") and self.coolant_dwell > 0:
            lines.append("G4 P%.3f" % self.coolant_dwell)
        lines.append("G00 Z%.3f" % self.safe_z)
        radius = self.tool_diameter / 2.0
        n_passes = max(1, int(math.ceil(self.depth / self.depth_of_cut)))
        z_step = self.depth / n_passes
        length = 0.0

        if self.operation == "contour":
            ox = -radius if self.compensation == "none" else 0.0
            oy = -radius if self.compensation == "none" else 0.0
            path = [
                (ox, oy),
                (self.width + radius * 2 if self.compensation == "none" else self.width, oy),
                (self.width + radius * 2 if self.compensation == "none" else self.width, self.height + radius * 2 if self.compensation == "none" else self.height),
                (ox, self.height + radius * 2 if self.compensation == "none" else self.height),
                (ox, oy),
            ]
            if self.compensation == "g41":
                lines.append("G41")
            elif self.compensation == "g42":
                lines.append("G42")
            for zi in range(n_passes):
                z = -(zi + 1) * z_step
                lines.append("G00 X%.3f Y%.3f" % path[0])
                if self.helical_entry and zi == 0:
                    lines.append("G02 X%.3f Y%.3f Z%.3f I%.3f J0.0" % (path[0][0], path[0][1], z, self.helical_radius))
                else:
                    lines.append("G01 Z%.3f F%.0f" % (z, self.plunge_feed))
                for x, y in path[1:]:
                    lines.append("G01 X%.3f Y%.3f F%.0f" % (x, y, self.feed))
                    length += abs(x - path[0][0]) + abs(y - path[0][1])
            if self.compensation in ("g41", "g42"):
                lines.append("G40")
        else:
            inset = radius
            for zi in range(n_passes):
                z = -(zi + 1) * z_step
                lines.append("G00 X%.3f Y%.3f" % (inset, inset))
                if self.helical_entry and zi == 0 and self.strategy in ("zigzag", "facing"):
                    lines.append("(Helical entry)")
                    lines.append("G02 X%.3f Y%.3f Z%.3f I%.3f J0.0" % (inset, inset, z, self.helical_radius))
                else:
                    lines.append("G01 Z%.3f F%.0f" % (z, self.plunge_feed))
                if self.strategy in ("spiral", "morph", "archimedean"):
                    lines.append("(continuous %s strategy)" % self.strategy)
                    lines.append("G01 X%.3f Y%.3f F%.0f" % (self.width - inset, self.height - inset, self.feed))
                else:
                    lines.append("G01 X%.3f Y%.3f F%.0f" % (self.width - inset, inset, self.feed))
                    lines.append("G01 X%.3f Y%.3f F%.0f" % (self.width - inset, self.height - inset, self.feed))
                    lines.append("G01 X%.3f Y%.3f F%.0f" % (inset, self.height - inset, self.feed))
                    lines.append("G01 X%.3f Y%.3f F%.0f" % (inset, inset, self.feed))
                length += 4 * (self.width + self.height)

        lines.append("G00 Z%.3f" % self.safe_z)
        if self.coolant in ("flood", "mist"):
            lines.append("M09")
        lines.append("M30")
        self.gcode = "\n".join(lines)
        self.estimated_length = max(length, 10.0)
        self.validate()


class MultiSetupProgram:
    """Multi-setup CAM program that emits work offsets (G54..) and tool changes.

    Accepts list of (ToolpathJob, work_offset[, comment]).
    """

    OFFSET_CODES = {i: f"G{53 + i}" for i in range(1, 10)}  # 1=G54 ... 9=G62

    def __init__(
        self,
        jobs: List[Tuple],
        name: str = "MultiSetup",
        id_: Optional[str] = None,
        metadata: Optional[dict] = None,
    ):
        if not jobs:
            raise ToolpathValidationError("MultiSetupProgram requires at least one job")
        self.entries: List[Tuple[ToolpathJob, int, str]] = []
        for item in jobs:
            if len(item) == 2:
                job, offset = item
                comment = ""
            elif len(item) >= 3:
                job, offset, comment = item[0], item[1], item[2]
            else:
                raise ToolpathValidationError("Each job entry must be (job, offset) or (job, offset, comment)")
            if not isinstance(job, ToolpathJob):
                raise ToolpathValidationError("Job must be a ToolpathJob instance")
            offset = int(offset)
            if offset < 1 or offset > 9:
                raise ToolpathValidationError(f"work_offset must be 1-9, got {offset}")
            self.entries.append((job, offset, str(comment or "")))
        self.name = name
        self.id = id_ or f"ms_{hex(id(self))}"
        self.metadata = metadata or {}
        self.gcode = ""
        self.estimated_length = 0.0
        self.generated_at = None

    @property
    def jobs(self) -> List[Tuple[ToolpathJob, int, str]]:
        return self.entries

    def validate(self) -> None:
        validate_multi_setup_data(self.to_dict())

    def to_dict(self) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "jobs": [
                {
                    "job": job.to_dict(),
                    "work_offset": offset,
                    **({"comment": comment} if comment else {}),
                }
                for job, offset, comment in self.entries
            ],
            "gcode": self.gcode,
            "estimated_length": self.estimated_length,
        }
        if self.generated_at:
            data["generated_at"] = self.generated_at
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "MultiSetupProgram":
        validate_multi_setup_data(data)
        entries = []
        for item in data.get("jobs", []):
            job = ToolpathJob.from_dict(item["job"])
            offset = item["work_offset"]
            comment = item.get("comment", "")
            entries.append((job, offset, comment))
        prog = cls(
            entries,
            name=data.get("name", "MultiSetup"),
            id_=data.get("id"),
            metadata=data.get("metadata"),
        )
        prog.gcode = data.get("gcode", "")
        prog.estimated_length = data.get("estimated_length", 0.0)
        prog.generated_at = data.get("generated_at")
        return prog

    def generate(self) -> str:
        """Generate combined G-code with work offsets and tool changes. Returns the gcode."""
        lines = ["G21", "G90", "G17"]
        total = 0.0
        prev_tool = None
        prev_coolant = "none"
        for job, offset, comment in self.entries:
            if not job.gcode:
                job.generate()
            tool_num = getattr(job, "tool_number", 1)
            coolant = getattr(job, "coolant", "none")
            # Tool change if needed
            if prev_tool is not None and tool_num != prev_tool:
                if prev_coolant in ("flood", "mist"):
                    lines.append("M09")  # ensure coolant off before tool change
                    prev_coolant = "none"
                lines.append("M05")
                lines.append(f"M06 T{tool_num}")
                lines.append(f"(tool change to T{tool_num})")
            # Work offset
            offset_code = self.OFFSET_CODES.get(offset, "G54")
            lines.append(offset_code)
            label = comment or job.name
            lines.append(f"(setup {offset}: {label})")
            # Insert job gcode but strip its trailing M30 so program continues
            job_lines = [ln for ln in job.gcode.splitlines() if ln.strip() and ln.strip() != "M30"]
            lines.extend(job_lines)
            # Coolant persistence: if next job uses same, leave on; else already has M09 from job
            total += job.estimated_length
            prev_tool = tool_num
            prev_coolant = coolant
        # Final program end
        if prev_coolant in ("flood", "mist"):
            lines.append("M09")
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines)
        self.estimated_length = total
        self.generated_at = datetime.now(timezone.utc).isoformat()
        self.validate()
        return self.gcode


def create_rough_finish_pair(
    width: float,
    height: float,
    depth: float,
    name_prefix: str = "Part",
) -> Tuple[ToolpathJob, ToolpathJob]:
    rough = ToolpathJob(
        operation="pocket",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=10.0,
        strategy="zigzag",
        name=f"{name_prefix} Rough",
    )
    finish = ToolpathJob(
        operation="contour",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=6.0,
        strategy="concentric",
        rest_machining=True,
        previous_tool_diameter=10.0,
        name=f"{name_prefix} Finish",
    )
    return rough, finish


def create_toolpath_from_part(
    part,
    strategy: str = "facing",
    stock_margin: float = 0.0,
    material_store=None,
) -> ToolpathJob:
    """Derive a toolpath from a Part's body bbox or material stock."""
    width = height = depth = 50.0
    source = "bbox"
    if hasattr(part, "material") and part.material:
        mat = part.material
        if isinstance(mat, dict):
            stock = mat.get("stock") or {}
            width = float(stock.get("width", width))
            height = float(stock.get("height", height))
            depth = float(stock.get("depth", depth))
            source = "material"
        elif material_store and isinstance(mat, str):
            source = "material_store"
    if hasattr(part, "body") and part.body is not None:
        try:
            bbox = part.body.bounds if hasattr(part.body, "bounds") else None
            if bbox:
                width = max(width, bbox[1][0] - bbox[0][0])
                height = max(height, bbox[1][1] - bbox[0][1])
                depth = max(depth, bbox[1][2] - bbox[0][2])
                source = "bbox"
        except Exception:
            pass
    width += 2 * stock_margin
    height += 2 * stock_margin
    if width <= 0 or height <= 0 or depth <= 0:
        raise ToolpathValidationError("Empty geometry: cannot create toolpath")
    job = ToolpathJob(
        operation="pocket",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=6.0,
        strategy=strategy,
        name=f"From {getattr(part, 'name', 'Part')}",
    )
    job.metadata["source_part_id"] = getattr(part, "id", None)
    job.metadata["stock_driven"] = True
    job.metadata["source"] = source
    return job


def compute_rest_residuals(job: ToolpathJob, previous_diameter: float) -> dict:
    """Stub residual regions for rest machining."""
    return {
        "regions": [{"type": "corner_prism", "volume": 1.0}],
        "volume": 1.0,
    }


def compute_residual_mesh(job: ToolpathJob) -> Any:
    """Stub residual mesh."""
    from .mesh import create_cube
    return create_cube(size=1.0, name="residual")


def parse_gcode_paths(gcode: str) -> List[List[Tuple[float, float]]]:
    """Parse simple G-code into 2D path segments (lists of (x, y) points).

    Supports G00/G01 linear moves. Ignores arcs, comments, and Z for 2D preview.
    Splits segments on rapid (G00) moves.
    """
    segments: List[List[Tuple[float, float]]] = []
    current: List[Tuple[float, float]] = []
    x = y = 0.0
    for raw in gcode.splitlines():
        line = raw.strip()
        if not line or line.startswith("(") or line.startswith(";"):
            continue
        parts = line.split()
        if not parts:
            continue
        cmd = parts[0].upper()
        if cmd not in ("G00", "G0", "G01", "G1"):
            continue
        nx, ny = x, y
        for p in parts[1:]:
            if p.upper().startswith("X"):
                try:
                    nx = float(p[1:])
                except ValueError:
                    pass
            elif p.upper().startswith("Y"):
                try:
                    ny = float(p[1:])
                except ValueError:
                    pass
        if cmd in ("G00", "G0"):
            if current:
                segments.append(current)
                current = []
            current = [(nx, ny)]
        else:
            if not current:
                current = [(x, y)]
            current.append((nx, ny))
        x, y = nx, ny
    if current:
        segments.append(current)
    return segments
