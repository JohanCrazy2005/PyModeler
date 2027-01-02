"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Generates simple 2.5D pocket/contour G-code with origin offsets, coolant, helical entry,
compensation (G41/G42), adaptive stepover, and rest-machining residuals.

Residual helpers support stock Boolean cut (when engine available) or AABB fallback,
non-rect centroid-scale offset prisms, multi-body union residual, and overlay dicts
for UI visualization.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import jsonschema
from jsonschema import Draft202012Validator

from .mesh import Mesh, create_cube
from .boolean import mesh_boolean, BooleanError, preferred_boolean_engine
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

# Simple in-memory tool table (tool_number -> diameter in mm). Override via job.metadata["tool_table"].
DEFAULT_TOOL_TABLE: Dict[int, float] = {
    1: 6.0,
    2: 3.175,
    3: 8.0,
    4: 10.0,
    5: 12.0,
    6: 4.0,
    7: 2.0,
    8: 16.0,
}


def lookup_tool_diameter(
    tool_number: int,
    tool_table: Optional[Dict[Any, float]] = None,
    fallback: float = 6.0,
) -> float:
    """Look up nominal tool diameter from a tool table (tool_number -> diameter).

    Accepts int or string keys. Falls back to *fallback* (or DEFAULT_TOOL_TABLE) if missing.
    """
    table = tool_table if tool_table is not None else DEFAULT_TOOL_TABLE
    key = int(tool_number)
    if key in table:
        return float(table[key])
    # try string key
    if str(key) in table:
        return float(table[str(key)])
    return float(fallback)


def resolve_compensation(
    compensation: str,
    tool_number: int,
    tool_diameter: float,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Resolve cutter compensation details (G41/G42 + wear / tool-table lookup).

    Returns a dict describing what the G-code emitter should do:
      - active (bool)
      - code ("G41" | "G42" | "none")
      - d_register (int, 1..99)
      - radius (float) — effective radius used for comments / future computer-comp
      - wear (float) — wear offset (positive = larger effective radius)
      - mode ("control" | "computer") — control emits G41/G42; computer is reserved for pre-offset
      - notes (str)
    """
    meta = metadata or {}
    code = (compensation or "none").upper()
    active = code in ("G41", "G42")
    d_reg = int(meta.get("d_register", tool_number))
    d_reg = max(1, min(99, d_reg))

    # Prefer explicit table radius, then tool_table lookup, then job diameter.
    table = meta.get("tool_table")
    if isinstance(table, dict):
        nom_d = lookup_tool_diameter(tool_number, table, fallback=tool_diameter)
    else:
        nom_d = lookup_tool_diameter(tool_number, None, fallback=tool_diameter)

    # Allow per-job override of the diameter used for compensation.
    nom_d = float(meta.get("compensation_diameter", nom_d))
    wear = float(meta.get("wear_offset", 0.0))
    radius = max(0.0, nom_d / 2.0 + wear)

    mode = str(meta.get("compensation_mode", "control")).lower()
    if mode not in ("control", "computer"):
        mode = "control"

    notes = f"{code} D{d_reg} R={radius:.3f} (nom D={nom_d:.3f} wear={wear:+.3f})"
    return {
        "active": active,
        "code": code if active else "none",
        "d_register": d_reg,
        "radius": radius,
        "wear": wear,
        "mode": mode,
        "notes": notes,
    }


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
        if not (1 <= int(tool_number) <= 99):
            raise ToolpathValidationError(f"tool_number must be in 1..99, got {tool_number}")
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
            "metadata": self.metadata,
            "gcode": self.gcode,
            "estimated_length": self.estimated_length,
        }
        if self.generated_at:
            data["generated_at"] = self.generated_at
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "ToolpathJob":
        validate_toolpath_data(data)
        job = cls(**{k: v for k, v in data.items() if k not in ("gcode", "estimated_length", "generated_at", "metadata")})
        job.gcode = data.get("gcode", "")
        job.estimated_length = float(data.get("estimated_length", 0.0))
        job.generated_at = data.get("generated_at")
        job.metadata = data.get("metadata", {})
        return job

    def validate(self) -> None:
        validate_toolpath_data(self.to_dict())

    def generate(self) -> str:
        lines: List[str] = []
        lines.append("(PyModeler Toolpath)")
        lines.append(f"(Job: {self.name})")
        lines.append("G21" if self.unit == "mm" else "G20")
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
                    lines.append(f"G00 X{cx - w / 2:.3f} Y{cy - h / 2:.3f}")
                    lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")
                    lines.append(f"G01 X{cx + w / 2:.3f} F{self.feed}")
                    lines.append(f"G01 Y{cy + h / 2:.3f}")
                    lines.append(f"G01 X{cx - w / 2:.3f}")
                    lines.append(f"G01 Y{cy - h / 2:.3f}")
                    lines.append(f"G00 Z{self.safe_z:.3f}")
            else:
                res = compute_rest_residuals(self.width, self.height, self.previous_tool_diameter, self.tool_diameter)
                if res["residual_area"] > 0:
                    lines.append("(Rest residual corner regions)")
                    for r in res["regions"]:
                        lines.append(f"(Rest region {r['name']})")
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
            comp = resolve_compensation(
                self.compensation,
                self.tool_number,
                self.tool_diameter,
                self.metadata,
            )
            if comp["active"] and comp["mode"] == "control":
                lines.append(f"(Compensation {comp['notes']})")
                lines.append(f"{comp['code']} D{comp['d_register']}")
            elif comp["active"] and comp["mode"] == "computer":
                lines.append(f"(Computer compensation {comp['notes']} — path not pre-offset in this stub)")
            if self.helical_entry and self.helix_radius > 0:
                pitch = self.helix_pitch if self.helix_pitch > 0 else max(self.tool_diameter * 0.5, self.depth / 3.0)
                turns = max(1, int(self.depth / pitch) + 1)
                lines.append(f"(Helical entry r={self.helix_radius:.2f} pitch={pitch:.2f} turns={turns})")
                z = 0.0
                for t in range(turns):
                    z = min(self.depth, z + pitch)
                    lines.append(f"{self.lead_arc_cmd} X{start_x:.3f} Y{start_y:.3f} Z{-z:.3f} R{self.helix_radius:.3f} F{self.plunge_feed}")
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
            if comp["active"] and comp["mode"] == "control":
                lines.append("G40")
            lines.append(f"G00 Z{self.safe_z:.3f}")
        if self.coolant != "none":
            lines.append("M09")
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        if not self.rest_machining:
            base_len = estimate_fill_length(self.width, self.height, self.depth, self.tool_diameter, self.stepover_fraction, self.strategy)
        else:
            base_len = max(10.0, self.width + self.height + self.depth * 2)
        if self.adaptive_stepover:
            factor = 1.0 + (1.0 - self.adaptive_outer_factor) * 0.6
            self.estimated_length = base_len * factor
        else:
            self.estimated_length = base_len
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode


class MultiSetupProgram:
    """Collection of ToolpathJobs with work-offset sequencing."""

    def __init__(self, entries: List[Tuple[ToolpathJob, int]], name: str = "Multi-Setup"):
        self.entries = list(entries)
        self.name = name
        self.gcode = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "jobs": [{"job": j.to_dict(), "offset": off} for j, off in self.entries],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MultiSetupProgram":
        validate_multi_setup_data(data)
        entries = []
        for item in data.get("jobs", []):
            job = ToolpathJob.from_dict(item["job"])
            entries.append((job, int(item.get("offset", 1))))
        return cls(entries, name=data.get("name", "Multi-Setup"))

    def validate(self) -> None:
        validate_multi_setup_data(self.to_dict())

    def generate(self) -> str:
        lines = [f"(PyModeler Multi-Setup: {self.name})", "G21", "G90"]
        for job, offset in self.entries:
            lines.append(f"(Setup G{53 + offset})")
            lines.append(f"G{53 + offset}")
            job_gcode = job.generate()
            body = [ln for ln in job_gcode.splitlines() if not ln.startswith("(PyModeler") and ln not in ("M30", "M05")]
            lines.extend(body)
            lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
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
    """Create a rectangular stock Mesh (axis-aligned box)."""
    mesh = create_cube(size=1.0, name=name)
    sx, sy, sz = width, height, depth
    mesh.vertices = [
        [v[0] * sx + origin_x + sx / 2.0, v[1] * sy + origin_y + sy / 2.0, v[2] * sz + origin_z + sz / 2.0]
        for v in mesh.vertices
    ]
    return mesh


def _aabb_volume(mesh: Mesh) -> float:
    try:
        mins, maxs = mesh.get_aabb()
        dx = max(0.0, maxs[0] - mins[0])
        dy = max(0.0, maxs[1] - mins[1])
        dz = max(0.0, maxs[2] - mins[2])
        return dx * dy * dz
    except Exception:
        return 0.0


def compute_residual_against_stock(stock: Mesh, machined: Mesh) -> Dict[str, Any]:
    """Compute residual volume of stock minus machined.

    Uses Boolean cut when a robust engine is available; otherwise AABB volume difference.
    Returns dict with volume, method, mesh (optional), notes, stock_volume, machined_volume.
    """
    stock_vol = _aabb_volume(stock)
    mach_vol = _aabb_volume(machined)
    result: Dict[str, Any] = {
        "volume": 0.0,
        "method": "aabb_diff",
        "mesh": None,
        "notes": "AABB fallback (no Boolean engine or cut failed)",
        "stock_volume": stock_vol,
        "machined_volume": mach_vol,
    }
    engine = preferred_boolean_engine()
    try:
        residual = mesh_boolean(stock, machined, "cut", name="Residual")
        if residual is not None and len(getattr(residual, "faces", [])) > 0:
            result["mesh"] = residual
            result["method"] = "boolean_cut"
            result["volume"] = max(0.0, stock_vol - mach_vol)
            result["notes"] = f"Boolean cut residual (engine={engine or 'trimesh'})"
            return result
    except (BooleanError, Exception):
        pass
    result["volume"] = max(0.0, stock_vol - mach_vol)
    if result["volume"] > 0:
        result["mesh"] = create_stock_box(
            width=max(1.0, (stock_vol - mach_vol) ** (1 / 3) * 0.5),
            height=max(1.0, (stock_vol - mach_vol) ** (1 / 3) * 0.5),
            depth=1.0,
            name="ResidualApprox",
        )
    return result


def prepare_boolean_residual_overlay(
    stock: Mesh,
    machined: Mesh,
    residual_color: Optional[List[float]] = None,
    residual_alpha: float = 0.35,
    threshold: float = 0.0,
) -> Dict[str, Any]:
    """Build UI overlay dict from residual computation."""
    res = compute_residual_against_stock(stock, machined)
    overlay = dict(res)
    overlay["residual_color"] = residual_color or [1.0, 0.6, 0.1]
    overlay["residual_alpha"] = residual_alpha
    overlay["filtered"] = False
    if threshold > 0 and overlay["volume"] < threshold:
        overlay["volume"] = 0.0
        overlay["mesh"] = None
        overlay["filtered"] = True
        overlay["residual_threshold"] = threshold
        overlay["notes"] = (overlay.get("notes") or "") + " (filtered by threshold)"
    return overlay


def union_machined_meshes(machined_meshes: Sequence[Mesh]) -> Tuple[Mesh, str]:
    """Union a sequence of machined meshes.

    Prefers a true Boolean union when a robust engine (trueform / manifold3d) is available.
    Falls back to sequential mesh_boolean join, then simple concatenation.
    Returns (union_mesh, method_tag).
    """
    if not machined_meshes:
        return create_cube(0.1, name="EmptyMachined"), "empty"
    if len(machined_meshes) == 1:
        return machined_meshes[0], "single"

    engine = preferred_boolean_engine()
    # Prefer multi-mesh Boolean when a robust engine is present
    if engine in ("trueform", "manifold"):
        try:
            import trimesh
            import numpy as np
            tms = []
            for m in machined_meshes:
                tm = _to_trimesh_safe(m)
                if tm is not None:
                    tms.append(tm)
            if len(tms) >= 2:
                kwargs = {"engine": engine, "check_volume": False}
                result = trimesh.boolean.union(tms, **kwargs)
                if result is not None and len(result.faces) > 0:
                    from .boolean import _from_trimesh, repair_mesh
                    repaired = repair_mesh(_from_trimesh(result, name="MachinedUnion"))
                    return repaired, "boolean_union"
        except Exception:
            pass

    # Sequential join (works with any engine, including trimesh default)
    try:
        unioned = machined_meshes[0]
        for m in machined_meshes[1:]:
            unioned = mesh_boolean(unioned, m, "join", name="MachinedUnion")
        return unioned, "sequential_join"
    except Exception:
        pass

    # Final fallback: pure concatenation (AABB-style multi-body)
    try:
        from .boolean import _concatenate
        unioned = machined_meshes[0]
        for m in machined_meshes[1:]:
            unioned = _concatenate(unioned, m, name="MachinedUnion")
        return unioned, "concat_fallback"
    except Exception:
        return machined_meshes[0], "first_only"


def _to_trimesh_safe(mesh: Mesh):
    """Best-effort conversion used by multi-body union (avoids hard dependency)."""
    try:
        from .boolean import _to_trimesh
        return _to_trimesh(mesh, process=False)
    except Exception:
        return None


def prepare_multi_body_residual_overlay(
    stock: Mesh,
    machined_meshes: Sequence[Mesh],
    residual_color: Optional[List[float]] = None,
    residual_alpha: float = 0.35,
    threshold: float = 0.0,
) -> Dict[str, Any]:
    """Union of selected machined meshes, then residual against stock.

    When a robust Boolean engine is available the union is a true Boolean union.
    Otherwise sequential join or concatenation is used and the method tag reflects it.
    """
    if not machined_meshes:
        return prepare_boolean_residual_overlay(stock, create_cube(0.1), residual_color, residual_alpha, threshold)
    unioned, method_note = union_machined_meshes(machined_meshes)
    overlay = prepare_boolean_residual_overlay(stock, unioned, residual_color, residual_alpha, threshold)
    overlay["machined_count"] = len(machined_meshes)
    overlay["union_method"] = method_note
    overlay["method"] = overlay.get("method", "aabb_diff") + "_" + method_note
    overlay["notes"] = (overlay.get("notes") or "") + f" (machined_count={len(machined_meshes)}, union={method_note})"
    return overlay


def list_stock_mesh_candidates(objects: Sequence[Any]) -> List[Dict[str, Any]]:
    """Return candidate stock meshes, preferring those whose name contains 'stock'."""
    cands = []
    for obj in objects:
        mesh = getattr(obj, "mesh", None)
        name = getattr(obj, "name", "") or ""
        if mesh is not None and isinstance(mesh, Mesh):
            cands.append({"name": name, "mesh": mesh, "score": 1 if "stock" in name.lower() else 0})
    cands.sort(key=lambda c: -c["score"])
    return cands


def compute_rest_residuals(width: float, height: float, previous_tool_diameter: float = 0.0, current_tool_diameter: float = 6.0, **kwargs) -> Dict[str, Any]:
    """Four-corner residual regions for rest machining (pure geometry)."""
    prev = previous_tool_diameter
    tool = current_tool_diameter
    if prev <= tool or prev <= 0:
        return {"residual_area": 0.0, "regions": [], "corner_side": 0.0, "notes": "no residual"}
    side = max(1.0, prev / 2.0)
    regions = [
        {"name": "bottom-left", "center": [side / 2, side / 2], "side": side, "width": side, "height": side},
        {"name": "bottom-right", "center": [width - side / 2, side / 2], "side": side, "width": side, "height": side},
        {"name": "top-left", "center": [side / 2, height - side / 2], "side": side, "width": side, "height": side},
        {"name": "top-right", "center": [width - side / 2, height - side / 2], "side": side, "width": side, "height": side},
    ]
    area = 4 * side * side
    return {"residual_area": area, "regions": regions, "corner_side": side, "notes": f"Ø{prev:.2f} residual corners"}


def compute_residual_mesh(
    width: float,
    height: float,
    depth: float,
    previous_tool_diameter: float,
    current_tool_diameter: float,
) -> Dict[str, Any]:
    """Build a pure-prism residual mesh from four-corner regions (for overlay)."""
    res = compute_rest_residuals(width, height, previous_tool_diameter=previous_tool_diameter, current_tool_diameter=current_tool_diameter)
    if res["residual_area"] <= 0:
        return {"mesh": None, "method": "none", "residual_area": 0.0, "volume_estimate": 0.0, "notes": "no residual"}
    verts: List[List[float]] = []
    faces: List[List[int]] = []
    for r in res["regions"]:
        cx, cy = r["center"]
        s = r["side"]
        base = len(verts)
        hx, hy = s / 2, s / 2
        local = [
            [cx - hx, cy - hy, 0],
            [cx + hx, cy - hy, 0],
            [cx + hx, cy + hy, 0],
            [cx - hx, cy + hy, 0],
            [cx - hx, cy - hy, depth],
            [cx + hx, cy - hy, depth],
            [cx + hx, cy + hy, depth],
            [cx - hx, cy + hy, depth],
        ]
        verts.extend(local)
        box_faces = [
            [0, 1, 2, 3],
            [4, 7, 6, 5],
            [0, 4, 5, 1],
            [1, 5, 6, 2],
            [2, 6, 7, 3],
            [3, 7, 4, 0],
        ]
        faces.extend([[i + base for i in f] for f in box_faces])
    mesh = Mesh(vertices=verts, faces=faces, name="ResidualCorners")
    return {
        "mesh": mesh,
        "method": "pure_prisms",
        "residual_area": res["residual_area"],
        "volume_estimate": res["residual_area"] * depth,
        "notes": "corner prisms residual",
    }


def compute_nonrect_residual_mesh(
    profile_points: List[List[float]],
    depth: float,
    previous_tool_diameter: float = 0.0,
    current_tool_diameter: float = 6.0,
) -> Dict[str, Any]:
    """Centroid-scale offset residual prism for a closed profile (pure-Python)."""
    if len(profile_points) < 3:
        return {"mesh": None, "method": "none", "notes": "at least 3 points required", "offset_profile": [], "residual_area": 0.0}
    if previous_tool_diameter <= 0:
        return {"mesh": None, "method": "none", "notes": "no previous tool", "offset_profile": profile_points, "residual_area": 0.0}
    cx = sum(p[0] for p in profile_points) / len(profile_points)
    cy = sum(p[1] for p in profile_points) / len(profile_points)
    scale = max(0.5, 1.0 - (previous_tool_diameter - current_tool_diameter) / max(previous_tool_diameter, 1.0) * 0.3)
    offset_profile = [[cx + (p[0] - cx) * scale, cy + (p[1] - cy) * scale] for p in profile_points]
    n = len(offset_profile)
    verts = [[p[0], p[1], 0.0] for p in offset_profile] + [[p[0], p[1], depth] for p in offset_profile]
    faces = []
    for i in range(1, n - 1):
        faces.append([0, i, i + 1])
    for i in range(1, n - 1):
        faces.append([n, n + i + 1, n + i])
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j])
        faces.append([i, n + j, n + i])
    mesh = Mesh(vertices=verts, faces=faces, name="NonRectResidual")
    oxs = [p[0] for p in offset_profile]
    oys = [p[1] for p in offset_profile]
    area = (max(oxs) - min(oxs)) * (max(oys) - min(oys)) * 0.5
    return {
        "mesh": mesh,
        "method": "pure_offset_prisms",
        "notes": "profile offset residual (centroid-scale)",
        "offset_profile": offset_profile,
        "residual_area": max(0.0, area),
    }


def extract_clearing_regions_from_mesh(mesh: Mesh, tool_diameter: float = 6.0) -> List[Dict[str, Any]]:
    """Extract simple rectangular clearing regions from a residual mesh AABB."""
    try:
        mins, maxs = mesh.get_aabb()
        w = maxs[0] - mins[0]
        h = maxs[1] - mins[1]
        if w < 1e-3 or h < 1e-3:
            return []
        cx = (mins[0] + maxs[0]) / 2
        cy = (mins[1] + maxs[1]) / 2
        return [{"name": "clearing", "center": [cx, cy], "width": w, "height": h, "tool_diameter": tool_diameter}]
    except Exception:
        return []


def attach_boolean_residual(job: ToolpathJob, residual_result: Dict[str, Any]) -> None:
    """Attach residual regions from a residual computation into job.metadata."""
    regions = extract_clearing_regions_from_mesh(residual_result.get("mesh")) if residual_result.get("mesh") else []
    job.metadata["residual_regions"] = regions
    job.metadata["residual_method"] = residual_result.get("method", "unknown")
    job.metadata["residual_volume"] = residual_result.get("volume", 0.0)


def create_toolpath_from_part(part, **kwargs) -> ToolpathJob:
    """Factory: rough toolpath sized to a Part's bounding box (stub)."""
    return ToolpathJob(name=getattr(part, "name", "PartToolpath"), **kwargs)


def create_rough_finish_pair(width: float = 50.0, height: float = 30.0, depth: float = 5.0, rough_tool_diameter: float = 10.0, finish_tool_diameter: float = 6.0, **kwargs) -> Tuple[ToolpathJob, ToolpathJob]:
    """Create a rough + finish pair of ToolpathJobs. Finish is marked for rest machining."""
    rough = ToolpathJob(name="Rough", width=width, height=height, depth=depth, tool_diameter=rough_tool_diameter, strategy="zigzag", **kwargs)
    finish = ToolpathJob(
        name="Finish", width=width, height=height, depth=depth,
        tool_diameter=finish_tool_diameter, strategy="concentric",
        rest_machining=True, previous_tool_diameter=rough_tool_diameter, **kwargs
    )
    return rough, finish


def _bbox_from_part(part) -> Tuple[float, float, float]:
    """Extract width/height/depth from a Part (AABB of first body or defaults)."""
    try:
        bodies = getattr(part, "bodies", None) or []
        if bodies:
            mins, maxs = bodies[0].get_aabb()
            return (maxs[0] - mins[0], maxs[1] - mins[1], maxs[2] - mins[2])
    except Exception:
        pass
    return (50.0, 30.0, 10.0)


def parse_gcode_paths(gcode: str) -> List[List[Tuple[float, float]]]:
    """Parse simple G0/G1 XY moves into path segments for preview."""
    segs: List[List[Tuple[float, float]]] = []
    current: List[Tuple[float, float]] = []
    x, y = 0.0, 0.0
    for line in gcode.splitlines():
        line = line.strip().upper()
        if not line or line.startswith("("):
            continue
        if line.startswith("G0") or line.startswith("G1") or line.startswith("G00") or line.startswith("G01"):
            parts = line.split()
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
            if current and (nx != x or ny != y):
                current.append((nx, ny))
            elif not current:
                current = [(nx, ny)]
            x, y = nx, ny
            if line.startswith("G0") and len(current) > 1:
                segs.append(current)
                current = [(x, y)]
    if len(current) > 1:
        segs.append(current)
    return segs if segs else ([[(0, 0), (10, 0)]] if gcode.strip() else [])


try:
    from .sketch_profile_cam import extract_profile_segments, offset_profile_segments, generate_sketch_profile_gcode
except ImportError:
    pass
