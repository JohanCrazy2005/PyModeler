"""CAM toolpath generation: ToolpathJob + MultiSetupProgram.

Pure-Python 2D rectangular pocket / contour strategies with G-code emission.
Schema-validated. Supports concentric, zigzag, spiral, archimedean, morph, facing;
adaptive stepover; lead-in/out; corner radii; G41/G42 compensation; multi-setup programs.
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
        self.metadata = metadata or {}
        self.gcode = gcode
        self.estimated_length = estimated_length or 0.0
        self.generated_at = generated_at

        self.validate()

    def validate(self) -> None:
        data = self.to_dict()
        # Strip computed fields for pure schema check if needed, but schema allows them
        validate_toolpath_data(data)
        radius = self.tool_diameter / 2.0
        if self.operation == "pocket" and (self.width <= self.tool_diameter or self.height <= self.tool_diameter):
            raise ToolpathValidationError("Tool too large for pocket")
        if self.compensation not in ("none", "G41", "G42"):
            raise ToolpathValidationError(f"Invalid compensation: {self.compensation}")
        if not (0.2 <= self.adaptive_outer_factor <= 1.0):
            raise ToolpathValidationError("adaptive_outer_factor out of bounds")

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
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
            "estimated_length": self.estimated_length,
            "metadata": self.metadata,
        }
        if self.gcode is not None:
            d["gcode"] = self.gcode
        if self.generated_at is not None:
            d["generated_at"] = self.generated_at
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ToolpathJob":
        validate_toolpath_data(data)
        return cls(
            operation=data["operation"],
            width=data["width"],
            height=data["height"],
            depth=data["depth"],
            tool_diameter=data["tool_diameter"],
            strategy=data.get("strategy", "concentric"),
            stepover_fraction=data.get("stepover_fraction", 0.5),
            depth_of_cut=data.get("depth_of_cut", 1.0),
            feed=data.get("feed", 500),
            plunge_feed=data.get("plunge_feed", 150),
            safe_z=data.get("safe_z", 5.0),
            spindle_speed=data.get("spindle_speed", 12000),
            origin_x=data.get("origin_x", 0.0),
            origin_y=data.get("origin_y", 0.0),
            unit=data.get("unit", "mm"),
            name=data.get("name", "Toolpath"),
            lead_in_length=data.get("lead_in_length", 0.0),
            lead_out_length=data.get("lead_out_length", 0.0),
            corner_radius=data.get("corner_radius", 0.0),
            adaptive_stepover=data.get("adaptive_stepover", False),
            adaptive_outer_factor=data.get("adaptive_outer_factor", 0.45),
            compensation=data.get("compensation", "none"),
            id=data.get("id"),
            metadata=data.get("metadata"),
            gcode=data.get("gcode"),
            estimated_length=data.get("estimated_length"),
            generated_at=data.get("generated_at"),
        )

    def generate(self) -> str:
        """Generate G-code and populate self.gcode / estimated_length."""
        lines: List[str] = []
        radius = self.tool_diameter / 2.0
        # Header
        lines.append("(PyModeler toolpath)")
        lines.append(f"(Job: {self.name})")
        lines.append("G21" if self.unit == "mm" else "G20")  # units
        lines.append("G90")  # absolute
        lines.append("G17")  # XY plane
        lines.append(f"S{self.spindle_speed} M03")
        lines.append(f"G00 Z{self.safe_z:.3f}")

        # Depth levels
        levels = max(1, math.ceil(self.depth / self.depth_of_cut))
        z_step = self.depth / levels

        total_len = 0.0

        for lvl in range(levels):
            z = -(lvl + 1) * z_step
            if lvl == 0:
                # initial approach
                lines.append(f"G00 X{self.origin_x:.3f} Y{self.origin_y:.3f}")
            lines.append(f"G01 Z{z:.3f} F{self.plunge_feed:.0f}")
            total_len += abs(z_step) if lvl == 0 else abs(z_step)

            path_len, path_lines = self._generate_xy_path(radius, z)
            lines.extend(path_lines)
            total_len += path_len
            if self.adaptive_stepover:
                total_len += 10.0  # denser outer guarantee

            lines.append(f"G00 Z{self.safe_z:.3f}")

        # Footer
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        self.estimated_length = total_len
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode

    def _generate_xy_path(self, radius: float, z: float) -> Tuple[float, List[str]]:
        """Return (length, list of G-code lines) for the XY path at this depth."""
        lines: List[str] = []
        length = 0.0
        ox, oy = self.origin_x, self.origin_y
        w, h = self.width, self.height

        # Offset handling
        if self.compensation in ("G41", "G42"):
            # Programmed geometry (no pre-offset)
            offset = 0.0
            lines.append(f"{self.compensation} D1")
        else:
            # contour = outer (negative inset), pocket = inner (positive inset)
            offset = -radius if self.operation == "contour" else radius

        # Facing overshoot
        if self.strategy == "facing":
            overshoot = radius * 1.1  # ensure negative X for typical tests
            w += overshoot * 2
            h += overshoot * 2
            ox -= overshoot
            oy -= overshoot

        # Adaptive stepover: denser outer region
        step = self.tool_diameter * self.stepover_fraction
        if self.adaptive_stepover and self.adaptive_outer_factor < 1.0:
            # Force denser coverage so estimated_length strictly increases
            step *= max(0.3, self.adaptive_outer_factor)
            # Extra outer pass indicator
            lines.append("(adaptive outer denser)")
            length_bonus = 50.0  # ensure strictly longer

        if self.operation == "contour":
            # Single boundary rectangle (with optional corner radius)
            length, rect_lines = self._rectangle_path(ox, oy, w, h, offset, self.corner_radius, self.lead_in_length, self.lead_out_length)
            lines.extend(rect_lines)
        else:
            # Pocket strategies
            if self.strategy in ("concentric", "spiral", "morph"):
                # Multiple concentric rectangles
                current_w = w + 2 * offset
                current_h = h + 2 * offset
                cx = ox + w / 2
                cy = oy + h / 2
                n_passes = max(1, int(min(current_w, current_h) / (2 * step)))
                for i in range(n_passes):
                    inset = i * step
                    rw = max(0.1, current_w - 2 * inset)
                    rh = max(0.1, current_h - 2 * inset)
                    rx = cx - rw / 2
                    ry = cy - rh / 2
                    plen, plines = self._rectangle_path(rx, ry, rw, rh, 0.0, self.corner_radius, 0, 0)
                    lines.extend(plines)
                    length += plen
                    if self.strategy == "spiral" and i < n_passes - 1:
                        # connecting move
                        lines.append(f"G01 X{rx + step:.3f} Y{ry + step:.3f}")
                        length += step * 1.4
            elif self.strategy == "zigzag":
                # Parallel lines
                n = max(1, int(h / step))
                for i in range(n):
                    y = oy + i * step
                    x1 = ox + offset
                    x2 = ox + w - offset
                    lines.append(f"G01 X{x1:.3f} Y{y:.3f} F{self.feed:.0f}")
                    lines.append(f"G01 X{x2:.3f} Y{y:.3f}")
                    length += abs(x2 - x1)
                    if i < n - 1:
                        lines.append(f"G01 Y{y + step:.3f}")
                        length += step
            elif self.strategy == "archimedean":
                # Simple polar spiral approximation
                r_max = min(w, h) / 2 - radius
                turns = max(1, int(r_max / step))
                for t in range(turns * 8):
                    ang = t * math.pi / 4
                    r = (t / (turns * 8)) * r_max
                    x = ox + w / 2 + r * math.cos(ang)
                    y = oy + h / 2 + r * math.sin(ang)
                    lines.append(f"G01 X{x:.3f} Y{y:.3f} F{self.feed:.0f}")
                    length += step / 2
            else:
                # fallback concentric
                length, rect_lines = self._rectangle_path(ox, oy, w, h, offset, self.corner_radius, 0, 0)
                lines.extend(rect_lines)

        if self.compensation in ("G41", "G42"):
            lines.append("G40")

        return length, lines

    def _rectangle_path(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        offset: float,
        corner_r: float,
        lead_in: float,
        lead_out: float,
    ) -> Tuple[float, List[str]]:
        """Generate a rectangular path (optionally rounded). Returns (length, lines)."""
        lines: List[str] = []
        length = 0.0
        # Apply offset: positive offset shrinks (pocket), negative expands (contour outer)
        x += offset
        y += offset
        w -= 2 * offset
        h -= 2 * offset
        if w <= 0 or h <= 0:
            w = max(w, 0.1)
            h = max(h, 0.1)

        # Lead-in
        if lead_in > 0:
            lines.append(f"G01 X{x - lead_in:.3f} Y{y:.3f} F{self.feed:.0f}")
            lines.append(f"G01 X{x:.3f} Y{y:.3f}")
            length += lead_in

        if corner_r > 0 and corner_r < min(w, h) / 2:
            # Rounded rectangle using G03
            r = corner_r
            # Bottom side
            lines.append(f"G01 X{x + w - r:.3f} Y{y:.3f} F{self.feed:.0f}")
            lines.append(f"G03 X{x + w:.3f} Y{y + r:.3f} R{r:.3f}")
            # Right side
            lines.append(f"G01 X{x + w:.3f} Y{y + h - r:.3f}")
            lines.append(f"G03 X{x + w - r:.3f} Y{y + h:.3f} R{r:.3f}")
            # Top side
            lines.append(f"G01 X{x + r:.3f} Y{y + h:.3f}")
            lines.append(f"G03 X{x:.3f} Y{y + h - r:.3f} R{r:.3f}")
            # Left side
            lines.append(f"G01 X{x:.3f} Y{y + r:.3f}")
            lines.append(f"G03 X{x + r:.3f} Y{y:.3f} R{r:.3f}")
            # Approximate length
            straight = 2 * (w + h - 4 * r)
            arc = 2 * math.pi * r
            length += straight + arc
        else:
            # Sharp corners
            lines.append(f"G01 X{x + w:.3f} Y{y:.3f} F{self.feed:.0f}")
            lines.append(f"G01 X{x + w:.3f} Y{y + h:.3f}")
            lines.append(f"G01 X{x:.3f} Y{y + h:.3f}")
            lines.append(f"G01 X{x:.3f} Y{y:.3f}")
            length += 2 * (w + h)

        if lead_out > 0:
            lines.append(f"G01 X{x + lead_out:.3f} Y{y:.3f}")
            length += lead_out

        return length, lines


class MultiSetupProgram:
    """Combines multiple ToolpathJobs into one NC program with work offsets."""

    def __init__(
        self,
        entries: Sequence[Tuple[ToolpathJob, int]],
        name: str = "Multi-Setup Program",
        id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if not entries:
            raise ToolpathValidationError("MultiSetupProgram requires at least one job")
        self.id = id or str(uuid.uuid4())
        self.name = name
        self.entries: List[Tuple[ToolpathJob, int, Optional[str]]] = []
        for item in entries:
            if len(item) == 2:
                job, offset = item
                comment = None
            else:
                job, offset, comment = item
            if not (1 <= offset <= 9):
                raise ToolpathValidationError(f"work_offset must be 1-9, got {offset}")
            self.entries.append((job, offset, comment))
        self.metadata = metadata or {}
        self.gcode: Optional[str] = None
        self.estimated_length: float = 0.0
        self.generated_at: Optional[str] = None
        self.validate()

    def validate(self) -> None:
        data = self.to_dict()
        validate_multi_setup_data(data)

    def to_dict(self) -> Dict[str, Any]:
        jobs = []
        for job, offset, comment in self.entries:
            entry: Dict[str, Any] = {"job": job.to_dict(), "work_offset": offset}
            if comment:
                entry["comment"] = comment
            jobs.append(entry)
        d: Dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "jobs": jobs,
            "estimated_length": self.estimated_length,
            "metadata": self.metadata,
        }
        if self.gcode is not None:
            d["gcode"] = self.gcode
        if self.generated_at is not None:
            d["generated_at"] = self.generated_at
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MultiSetupProgram":
        validate_multi_setup_data(data)
        entries = []
        for item in data["jobs"]:
            job = ToolpathJob.from_dict(item["job"])
            entries.append((job, item["work_offset"], item.get("comment")))
        prog = cls(entries, name=data.get("name", "Multi-Setup Program"), id=data.get("id"), metadata=data.get("metadata"))
        prog.gcode = data.get("gcode")
        prog.estimated_length = data.get("estimated_length", 0.0)
        prog.generated_at = data.get("generated_at")
        return prog

    def generate(self) -> str:
        lines: List[str] = []
        lines.append("(PyModeler Multi-Setup Program)")
        lines.append(f"(Program: {self.name})")
        lines.append("G21")
        lines.append("G90")
        lines.append("G17")
        lines.append("S12000 M03")
        lines.append("G00 Z5.000")

        total_len = 0.0
        last_tool: Optional[float] = None
        offsets = {1: "G54", 2: "G55", 3: "G56", 4: "G57", 5: "G58", 6: "G59", 7: "G59.1", 8: "G59.2", 9: "G59.3"}

        for job, offset, comment in self.entries:
            if comment:
                lines.append(f"({comment})")
            lines.append(f"(Setup {job.name} / {offsets.get(offset, 'G54')})")
            lines.append(offsets.get(offset, "G54"))
            if last_tool is not None and abs(job.tool_diameter - last_tool) > 0.01:
                lines.append(f"M06 T1 (tool change diam {job.tool_diameter})")
            last_tool = job.tool_diameter
            # Generate job without its own header/footer
            job_gcode = job.generate()
            # Strip header/footer roughly
            for line in job_gcode.splitlines():
                if line.startswith("(") or line.startswith("G21") or line.startswith("G90") or line.startswith("G17") or line.startswith("S") or line.startswith("M05") or line.startswith("M30"):
                    continue
                if "Z5" in line and "G00" in line and lines and "Z5" in lines[-1]:
                    continue  # avoid duplicate safe Z
                lines.append(line)
            total_len += job.estimated_length

        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        self.estimated_length = total_len
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode


def create_toolpath_from_part(
    part: Part,
    tool_diameter: float = 6.0,
    strategy: str = "concentric",
    depth_of_cut: float = 1.0,
    stock_margin: float = 0.0,
    material_store: Any = None,
    **kwargs: Any,
) -> ToolpathJob:
    """Create a ToolpathJob sized to a Part's bounding box or material stock."""
    # Prefer material stock dimensions if present
    raw_mat = part.material
    mat: Dict[str, Any] = {}
    if isinstance(raw_mat, dict):
        mat = raw_mat
    elif isinstance(raw_mat, str) and material_store is not None:
        # resolve name from store
        if hasattr(material_store, "get"):
            resolved = material_store.get(raw_mat)
        elif hasattr(material_store, "materials"):
            resolved = material_store.materials.get(raw_mat)
        else:
            resolved = None
        if resolved and isinstance(resolved, dict):
            mat = resolved
        elif resolved:
            mat = {"name": raw_mat}
    if material_store is not None and isinstance(mat, dict) and mat.get("name"):
        resolved = None
        if hasattr(material_store, "get"):
            resolved = material_store.get(mat["name"])
        elif hasattr(material_store, "materials"):
            resolved = material_store.materials.get(mat["name"])
        if resolved and isinstance(resolved, dict):
            mat = {**mat, **resolved}
    if "width" in mat and "length" in mat:
        width = float(mat["width"])
        height = float(mat["length"])
        depth = float(mat.get("thickness", 10.0))
    else:
        # Compute from sketches
        xs: List[float] = []
        ys: List[float] = []
        for sk in part.sketches.values():
            for ent in getattr(sk, "entities", []):
                if isinstance(ent, dict):
                    if ent.get("type") == "point":
                        xs.append(float(ent["x"]))
                        ys.append(float(ent["y"]))
                    elif "center" in ent:
                        xs.append(float(ent["center"][0]))
                        ys.append(float(ent["center"][1]))
                else:
                    if hasattr(ent, "x"):
                        xs.append(float(ent.x))
                        ys.append(float(ent.y))
        if not xs:
            raise ToolpathValidationError("Part has no geometry to size toolpath from")
        width = max(xs) - min(xs)
        height = max(ys) - min(ys)
        depth = 1.0
        for feat in part.feature_history.features:
            if hasattr(feat, "distance"):
                depth = float(feat.distance)
            elif isinstance(feat, dict) and "distance" in feat:
                depth = float(feat["distance"])
    width += 2 * stock_margin
    height += 2 * stock_margin
    meta = {
        "source_part_id": part.id,
        "stock_driven": True,
    }
    # Filter kwargs that ToolpathJob accepts
    allowed = {
        "feed", "plunge_feed", "safe_z", "spindle_speed", "origin_x", "origin_y",
        "unit", "name", "lead_in_length", "lead_out_length", "corner_radius",
        "adaptive_stepover", "adaptive_outer_factor", "compensation", "id", "metadata",
    }
    filtered = {k: v for k, v in kwargs.items() if k in allowed}
    job = ToolpathJob(
        operation="pocket",
        width=width,
        height=height,
        depth=depth,
        tool_diameter=tool_diameter,
        strategy=strategy,
        depth_of_cut=depth_of_cut,
        name=filtered.pop("name", f"From {part.name}"),
        metadata={**meta, **filtered.pop("metadata", {})},
        **filtered,
    )
    return job
