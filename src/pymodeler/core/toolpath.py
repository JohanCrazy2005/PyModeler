"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram."""
from __future__ import annotations
import json, math, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from jsonschema import Draft202012Validator

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
with open(_SCHEMA_DIR / "toolpath.schema.json", encoding="utf-8") as f:
    TOOLPATH_SCHEMA = json.load(f)
with open(_SCHEMA_DIR / "multi_setup.schema.json", encoding="utf-8") as f:
    MULTI_SETUP_SCHEMA = json.load(f)
_TOOLPATH_VALIDATOR = Draft202012Validator(TOOLPATH_SCHEMA)
_MULTI_VALIDATOR = Draft202012Validator(MULTI_SETUP_SCHEMA)

class ToolpathValidationError(ValueError):
    pass

def validate_toolpath_data(data: dict) -> None:
    errors = sorted(_TOOLPATH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        raise ToolpathValidationError("Toolpath schema validation failed:\n" + "\n".join(f"{list(e.path)}: {e.message}" for e in errors))

def validate_multi_setup_data(data: dict) -> None:
    errors = sorted(_MULTI_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        raise ToolpathValidationError("Multi-setup schema validation failed:\n" + "\n".join(f"{list(e.path)}: {e.message}" for e in errors))

class ToolpathJob:
    def __init__(self, operation="pocket", width=50.0, height=30.0, depth=5.0, tool_diameter=6.0,
                 strategy="concentric", stepover_fraction=0.5, depth_of_cut=1.0, feed=500.0,
                 plunge_feed=150.0, safe_z=5.0, spindle_speed=12000, origin_x=0.0, origin_y=0.0,
                 unit="mm", name="Toolpath", id=None, lead_in_length=0.0, lead_out_length=0.0,
                 corner_radius=0.0, adaptive_stepover=False, adaptive_outer_factor=0.45,
                 compensation="none", tool_number=1, coolant="none", coolant_dwell=0.0,
                 rest_machining=False, previous_tool_diameter=0.0, helical_entry=False,
                 helix_radius=0.0, helix_pitch=0.0, lead_arc_cmd="G03", metadata=None, **kwargs):
        if int(tool_number) < 1 or int(tool_number) > 99:
            raise ToolpathValidationError("tool_number must be in 1..99")
        if not (0.2 <= float(adaptive_outer_factor) <= 1.0):
            raise ToolpathValidationError("adaptive_outer_factor must be in [0.2, 1.0]")
        self.id = id or f"tp_{uuid.uuid4().hex[:8]}"
        self.name, self.operation = name, operation
        self.width, self.height, self.depth = float(width), float(height), float(depth)
        self.tool_diameter = float(tool_diameter)
        self.strategy, self.stepover_fraction = strategy, float(stepover_fraction)
        self.depth_of_cut, self.feed, self.plunge_feed = float(depth_of_cut), float(feed), float(plunge_feed)
        self.safe_z, self.spindle_speed = float(safe_z), int(spindle_speed)
        self.origin_x, self.origin_y, self.unit = float(origin_x), float(origin_y), unit
        self.lead_in_length, self.lead_out_length = float(lead_in_length), float(lead_out_length)
        self.corner_radius = float(corner_radius)
        self.adaptive_stepover, self.adaptive_outer_factor = bool(adaptive_stepover), float(adaptive_outer_factor)
        self.compensation, self.tool_number = compensation, int(tool_number)
        self.coolant, self.coolant_dwell = coolant, float(coolant_dwell)
        self.rest_machining, self.previous_tool_diameter = bool(rest_machining), float(previous_tool_diameter)
        self.helical_entry, self.helix_radius, self.helix_pitch = bool(helical_entry), float(helix_radius), float(helix_pitch)
        self.lead_arc_cmd = lead_arc_cmd if lead_arc_cmd in ("G02", "G03") else "G03"
        self.metadata = dict(metadata or {})
        self.gcode, self.estimated_length, self.generated_at = "", 0.0, None
        self.validate()

    def to_dict(self) -> dict:
        d = {k: getattr(self, k) for k in (
            "id","name","operation","width","height","depth","tool_diameter","strategy",
            "stepover_fraction","depth_of_cut","feed","plunge_feed","safe_z","spindle_speed",
            "origin_x","origin_y","unit","lead_in_length","lead_out_length","corner_radius",
            "adaptive_stepover","adaptive_outer_factor","compensation","tool_number","coolant",
            "coolant_dwell","rest_machining","previous_tool_diameter","helical_entry",
            "helix_radius","helix_pitch","lead_arc_cmd")}
        if self.gcode: d["gcode"] = self.gcode
        if self.estimated_length: d["estimated_length"] = self.estimated_length
        if self.generated_at: d["generated_at"] = self.generated_at
        if self.metadata: d["metadata"] = self.metadata
        return d

    def validate(self) -> None:
        validate_toolpath_data(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "ToolpathJob":
        validate_toolpath_data(data)
        return cls(**data)

    def generate(self) -> str:
        residual = 0.0
        if self.rest_machining and self.previous_tool_diameter > self.tool_diameter:
            residual = (self.previous_tool_diameter - self.tool_diameter) / 2.0

        lines = ["G21", "G90", f"T{self.tool_number} M06", f"(T{self.tool_number} diam {self.tool_diameter:.2f})",
                 f"S{self.spindle_speed} M03"]

        if self.rest_machining:
            if residual > 0:
                lines.append(f"(Rest machining residual ~{residual:.3f} from prev tool {self.previous_tool_diameter:.2f})")
                lines.append(f"(Rest residual from Ø{self.previous_tool_diameter:.2f})")
            else:
                lines.append("(No residual – previous tool diameter not larger than current)")

        if self.coolant == "flood":
            lines.append("M08")
            if self.coolant_dwell > 0: lines.append(f"G4 P{self.coolant_dwell:.3f}")
        elif self.coolant == "mist":
            lines.append("M07")
            if self.coolant_dwell > 0: lines.append(f"G4 P{self.coolant_dwell:.3f}")

        lines.append(f"G00 Z{self.safe_z:.3f}")

        # Prefer Boolean residual regions when attached via attach_boolean_residual
        residual_regions = None
        if self.rest_machining:
            residual_regions = self.metadata.get("residual_regions")
            if residual_regions and isinstance(residual_regions, list) and len(residual_regions) > 0:
                lines.append("(Using Boolean residual regions for rest machining)")

        if self.rest_machining and residual > 0 and residual_regions:
            # Emit clearing rectangles for each Boolean residual body AABB
            tool_r = self.tool_diameter / 2.0
            for region in residual_regions:
                cx, cy = region.get("center", (0.0, 0.0))
                rw = float(region.get("width", 1.0))
                rh = float(region.get("height", 1.0))
                half_w = max(rw / 2.0 - tool_r, 0.05)
                half_h = max(rh / 2.0 - tool_r, 0.05)
                rx0 = cx - half_w
                ry0 = cy - half_h
                rx1 = cx + half_w
                ry1 = cy + half_h
                name = region.get("name", "residual")
                lines.append(f"(Boolean residual region {name})")
                lines.append(f"G00 X{rx0:.3f} Y{ry0:.3f}")
                lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed:.0f}")
                lines += [
                    f"G01 X{rx1:.3f} Y{ry0:.3f} F{self.feed:.0f}",
                    f"G01 X{rx1:.3f} Y{ry1:.3f}",
                    f"G01 X{rx0:.3f} Y{ry1:.3f}",
                    f"G01 X{rx0:.3f} Y{ry0:.3f}",
                ]
                lines.append(f"G00 Z{self.safe_z:.3f}")
        elif self.rest_machining and residual > 0:
            # Fall back to rectangular corner squares
            residuals = compute_rest_residuals(
                self.width, self.height,
                self.previous_tool_diameter, self.tool_diameter
            )
            tool_r = self.tool_diameter / 2.0
            for region in residuals["regions"]:
                cx, cy = region["center"]
                side = region["side"]
                half = max(side / 2.0 - tool_r, 0.1)
                rx0 = cx - half
                ry0 = cy - half
                rx1 = cx + half
                ry1 = cy + half
                lines.append(f"(Rest region {region['name']})")
                lines.append(f"G00 X{rx0:.3f} Y{ry0:.3f}")
                lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed:.0f}")
                lines += [
                    f"G01 X{rx1:.3f} Y{ry0:.3f} F{self.feed:.0f}",
                    f"G01 X{rx1:.3f} Y{ry1:.3f}",
                    f"G01 X{rx0:.3f} Y{ry1:.3f}",
                    f"G01 X{rx0:.3f} Y{ry0:.3f}",
                ]
                lines.append(f"G00 Z{self.safe_z:.3f}")
        else:
            # Normal full pocket / contour path
            inset = self.tool_diameter / 2.0
            if residual > 0:
                inset += residual
            overshoot = self.tool_diameter if self.strategy == "facing" else 0.0
            x0 = self.origin_x + inset - overshoot
            y0 = self.origin_y + inset - overshoot
            x1 = self.origin_x + self.width - inset + overshoot
            y1 = self.origin_y + self.height - inset + overshoot
            lines.append(f"G00 X{x0:.3f} Y{y0:.3f}")
            lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed:.0f}")
            passes = 2 if self.adaptive_stepover else 1
            for p in range(passes):
                shrink = p * (self.tool_diameter * self.stepover_fraction * 0.5)
                px0, py0, px1, py1 = x0 + shrink, y0 + shrink, x1 - shrink, y1 - shrink
                if px1 <= px0 or py1 <= py0:
                    break
                lines += [
                    f"G01 X{px1:.3f} Y{py0:.3f} F{self.feed:.0f}",
                    f"G01 X{px1:.3f} Y{py1:.3f}",
                    f"G01 X{px0:.3f} Y{py1:.3f}",
                    f"G01 X{px0:.3f} Y{py0:.3f}",
                ]
            lines.append(f"G00 Z{self.safe_z:.3f}")

        if self.coolant != "none":
            lines.append("M09")
        lines += ["M05", "M30"]
        self.gcode = "\n".join(lines) + "\n"

        if self.rest_machining and residual > 0 and residual_regions:
            # Length based on Boolean residual regions
            total_side = sum(max(float(r.get("width", 1)), float(r.get("height", 1))) for r in residual_regions)
            base = len(residual_regions) * (4 * total_side / max(len(residual_regions), 1) + self.depth)
        elif self.rest_machining and residual > 0:
            # Length based on four small residual squares
            side = residual * 2  # approximate
            base = 4 * (4 * side + self.depth)
        else:
            base = 2 * (self.width + self.height) + self.depth
            if self.adaptive_stepover:
                base *= 1.4 + (1.0 - self.adaptive_outer_factor) * 0.5
            if self.strategy == "facing":
                base *= 1.15
            if residual > 0:
                base *= 1.05
        self.estimated_length = max(base, 1.0)
        self.generated_at = datetime.now(timezone.utc).isoformat()
        return self.gcode

class MultiSetupProgram:
    def __init__(self, jobs=None, name="MultiSetup", **kwargs):
        self.name, self.gcode, self.estimated_length = name, "", 0.0
        self._entries = []
        for item in (jobs or []):
            if isinstance(item, ToolpathJob):
                self._entries.append((item, 1, ""))
            elif isinstance(item, tuple):
                self._entries.append((item[0], int(item[1]), str(item[2]) if len(item) > 2 else ""))
            else:
                raise TypeError(type(item))
        if not self._entries:
            raise ToolpathValidationError("MultiSetupProgram requires at least one job")
        # Validate offsets early
        for _, offset, _ in self._entries:
            if not (1 <= int(offset) <= 9):
                raise ToolpathValidationError(f"work_offset must be 1..9, got {offset}")

    @property
    def jobs(self):
        return list(self._entries)

    @property
    def entries(self):
        """Alias for tests that expect .entries."""
        return list(self._entries)

    def validate(self):
        validate_multi_setup_data(self.to_dict())

    def generate(self) -> str:
        parts, total, prev = [], 0.0, None
        for i, (job, offset, comment) in enumerate(self._entries):
            g = 53 + min(max(int(offset), 1), 9)
            if comment:
                parts.append(f"({comment})")
            parts += [f"(G{g} setup {i})", f"({job.name})", f"G{g}"]
            if prev is not None and job.tool_number != prev:
                parts += ["M05", f"(tool change to T{job.tool_number})", f"M06 T{job.tool_number}"]
            if not job.gcode:
                job.generate()
            lines = job.gcode.rstrip().splitlines()
            if i < len(self._entries) - 1 and lines and lines[-1].strip() == "M30":
                lines = lines[:-1]
            parts.append("\n".join(lines))
            total += job.estimated_length or 0
            prev = job.tool_number
        self.gcode = "\n".join(parts) + "\n"
        self.estimated_length = total
        return self.gcode

    def to_dict(self) -> dict:
        d = {
            "name": self.name,
            "jobs": [
                {"job": j.to_dict(), "work_offset": o, **({"comment": c} if c else {})}
                for j, o, c in self._entries
            ],
        }
        if self.gcode:
            d["gcode"] = self.gcode
        if self.estimated_length:
            d["estimated_length"] = self.estimated_length
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "MultiSetupProgram":
        entries = []
        for item in data.get("jobs", []):
            if isinstance(item, dict) and "job" in item:
                entries.append(
                    (
                        ToolpathJob.from_dict(item["job"]),
                        int(item.get("work_offset", 1)),
                        item.get("comment", ""),
                    )
                )
            else:
                entries.append(ToolpathJob.from_dict(item))
        prog = cls(jobs=entries, name=data.get("name", "MultiSetup"))
        if "gcode" in data:
            prog.gcode = data["gcode"]
        if "estimated_length" in data:
            prog.estimated_length = data["estimated_length"]
        return prog

def create_rough_finish_pair(width, height, depth, rough_tool_diameter=10.0, finish_tool_diameter=6.0, name_prefix="Pocket", **kwargs):
    rough = ToolpathJob(width=width, height=height, depth=depth, tool_diameter=rough_tool_diameter, tool_number=1, name=f"{name_prefix} Rough", **kwargs)
    finish = ToolpathJob(width=width, height=height, depth=depth, tool_diameter=finish_tool_diameter, tool_number=2, rest_machining=True, previous_tool_diameter=rough_tool_diameter, name=f"{name_prefix} Finish", **kwargs)
    return rough, finish

def _bbox_from_part(part):
    """Return (width, height, depth) from the Part.

    Prefer the recomputed solid body mesh AABB via Part.get_body_aabb() /
    Mesh.get_aabb_size() when available. Fall back to sketch point extents
    + max extrude distance only when no body mesh exists.
    """
    try:
        if hasattr(part, "get_body_aabb"):
            aabb = part.get_body_aabb()
            if aabb is not None:
                mins, maxs = aabb
                return (
                    float(maxs[0] - mins[0]),
                    float(maxs[1] - mins[1]),
                    float(maxs[2] - mins[2]),
                )
        body = getattr(part, "body", None)
        if body is None and hasattr(part, "recompute"):
            body = part.recompute()
        if body is not None and hasattr(body, "get_aabb_size"):
            sizes = body.get_aabb_size()
            if sizes and max(sizes) > 0:
                return float(sizes[0]), float(sizes[1]), float(sizes[2])
        if body is not None and getattr(body, "vertices", None):
            if hasattr(body, "get_aabb"):
                mins, maxs = body.get_aabb()
                return (
                    float(maxs[0] - mins[0]),
                    float(maxs[1] - mins[1]),
                    float(maxs[2] - mins[2]),
                )
            xs = [float(v[0]) for v in body.vertices if len(v) >= 1]
            ys = [float(v[1]) for v in body.vertices if len(v) >= 2]
            zs = [float(v[2]) for v in body.vertices if len(v) >= 3]
            if xs and ys and zs:
                return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    except Exception:
        pass

    w = h = d = 0.0
    sketches = getattr(part, "sketches", {}) or {}
    history = getattr(part, "feature_history", None)
    features = getattr(history, "features", []) if history else []
    xs, ys = [], []
    for sk in sketches.values():
        for ent in (getattr(sk, "entities", None) or []):
            if isinstance(ent, dict) and ent.get("type") == "point":
                xs.append(float(ent.get("x", 0)))
                ys.append(float(ent.get("y", 0)))
        if not xs and hasattr(sk, "to_dict"):
            for ent in sk.to_dict().get("entities", []):
                if ent.get("type") == "point":
                    xs.append(float(ent.get("x", 0)))
                    ys.append(float(ent.get("y", 0)))
    if xs and ys:
        w, h = max(xs) - min(xs), max(ys) - min(ys)
    for feat in features:
        fd = feat if isinstance(feat, dict) else (feat.to_dict() if hasattr(feat, "to_dict") else {})
        if fd.get("type") == "extrude":
            try:
                d = max(d, abs(float(fd.get("distance", 0))))
            except Exception:
                pass
    return w, h, d

def create_toolpath_from_part(part, tool_diameter=6.0, strategy="concentric", stock_margin=0.0, material_store=None, **kwargs):
    width=height=depth=0.0
    mat = getattr(part, "material", None)
    if isinstance(mat, str) and material_store is not None:
        resolved = material_store.get(mat) if hasattr(material_store, "get") else None
        if resolved: mat = resolved
    if isinstance(mat, dict):
        width = float(mat.get("width") or 0); height = float(mat.get("length") or 0); depth = float(mat.get("thickness") or 0)
    if width<=0 or height<=0 or depth<=0:
        bw,bh,bd = _bbox_from_part(part)
        if width<=0: width=bw
        if height<=0: height=bh
        if depth<=0: depth=bd
    if width<=0 or height<=0 or depth<=0:
        raise ToolpathValidationError("No usable geometry or material stock found on Part")
    if not (isinstance(mat, dict) and mat.get("width") and mat.get("length") and mat.get("thickness")):
        width += 2*float(stock_margin); height += 2*float(stock_margin)
    meta = {"source_part_id": getattr(part, "id", None), "stock_driven": True}
    try:
        has_body = False
        if hasattr(part, "get_body_aabb"):
            has_body = part.get_body_aabb() is not None
        if not has_body:
            body = getattr(part, "body", None) or (part.recompute() if hasattr(part, "recompute") else None)
            has_body = body is not None and getattr(body, "vertices", None)
        meta["bbox_source"] = "body_mesh" if has_body else "sketch_fallback"
    except Exception:
        meta["bbox_source"] = "unknown"
    meta.update(kwargs.pop("metadata", {}) or {})
    return ToolpathJob(width=width, height=height, depth=depth, tool_diameter=tool_diameter, strategy=strategy, metadata=meta, **kwargs)

def parse_gcode_paths(gcode: str):
    segments, current = [], []
    x=y=0.0
    for raw in gcode.splitlines():
        line = raw.strip()
        if not line or line.startswith("(") or line.startswith(";"): continue
        parts = line.replace(","," ").split(); cmd=None; nx,ny=x,y
        for tok in parts:
            tu=tok.upper()
            if tu.startswith("G"): cmd=tu
            elif tu.startswith("X"):
                try: nx=float(tu[1:])
                except: pass
            elif tu.startswith("Y"):
                try: ny=float(tu[1:])
                except: pass
        if cmd in ("G00","G0"):
            if len(current)>=2: segments.append(current)
            current=[(nx,ny)]; x,y=nx,ny
        elif cmd in ("G01","G1","G02","G03","G2","G3"):
            if not current: current=[(x,y)]
            current.append((nx,ny)); x,y=nx,ny
    if len(current)>=2: segments.append(current)
    return segments


def compute_rest_residuals(width: float, height: float, previous_tool_diameter: float, current_tool_diameter: float = 0.0) -> dict:
    """Approximate residual stock left in the four corners of a rectangular pocket.

    When a larger tool leaves uncut corner regions, the residual side length is
    (previous_tool_diameter - current_tool_diameter) / 2.0. Returns a dict with
    residual_area, corner_side, regions list, and notes.
    """
    prev = float(previous_tool_diameter)
    curr = float(current_tool_diameter)
    if prev <= curr or prev <= 0:
        return {
            "residual_area": 0.0,
            "corner_side": 0.0,
            "regions": [],
            "notes": "No residual – previous tool not larger than current",
        }
    side = prev / 2.0  # uncut corner radius left by the previous tool
    area = 4.0 * side * side
    # Corner centers relative to pocket origin (0,0) to (width, height)
    # Bottom-left corner residual is near (0,0), etc.
    half = side / 2.0
    regions = [
        {"name": "bottom-left", "center": (half, half), "side": side},
        {"name": "bottom-right", "center": (width - half, half), "side": side},
        {"name": "top-left", "center": (half, height - half), "side": side},
        {"name": "top-right", "center": (width - half, height - half), "side": side},
    ]
    notes = f"Residual corner squares from Ø{prev:.2f} (side {side:.2f})"
    return {
        "residual_area": area,
        "corner_side": side,
        "regions": regions,
        "notes": notes,
    }


def compute_residual_mesh(width: float, height: float, depth: float, previous_tool_diameter: float, current_tool_diameter: float = 0.0) -> dict:
    """Build a simple Mesh of four residual corner prisms for visualization / stock overlay."""
    from pymodeler.core.mesh import Mesh

    residuals = compute_rest_residuals(width, height, previous_tool_diameter, current_tool_diameter)
    if residuals["residual_area"] <= 0:
        return {
            "mesh": None,
            "method": "none",
            "residual_area": 0.0,
            "notes": residuals["notes"],
            "volume_estimate": 0.0,
        }

    side = residuals["corner_side"]
    verts = []
    faces = []
    base_idx = 0
    for region in residuals["regions"]:
        cx, cy = region["center"]
        half = side / 2.0
        # 8 vertices of a box
        for z in (0.0, depth):
            for dx, dy in ((-half, -half), (half, -half), (half, half), (-half, half)):
                verts.append([cx + dx, cy + dy, z])
        # 6 faces (two triangles each? or quads – Mesh accepts quads or tris; use quads)
        # bottom, top, and 4 sides
        # Indices: 0-3 bottom, 4-7 top
        faces.extend([
            [base_idx + 0, base_idx + 1, base_idx + 2, base_idx + 3],  # bottom
            [base_idx + 4, base_idx + 7, base_idx + 6, base_idx + 5],  # top
            [base_idx + 0, base_idx + 4, base_idx + 5, base_idx + 1],  # front
            [base_idx + 1, base_idx + 5, base_idx + 6, base_idx + 2],  # right
            [base_idx + 2, base_idx + 6, base_idx + 7, base_idx + 3],  # back
            [base_idx + 3, base_idx + 7, base_idx + 4, base_idx + 0],  # left
        ])
        base_idx += 8

    mesh = Mesh(vertices=verts, faces=faces, name="ResidualCorners")
    volume = residuals["residual_area"] * float(depth)
    notes = f"Four residual corner prisms (side {side:.2f})"
    return {
        "mesh": mesh,
        "method": "pure_prisms",
        "residual_area": residuals["residual_area"],
        "notes": notes,
        "volume_estimate": volume,
    }


def create_stock_box(
    width: float,
    height: float,
    depth: float,
    origin_x: float = 0.0,
    origin_y: float = 0.0,
    origin_z: float = 0.0,
    name: str = "Stock",
) -> "Mesh":
    """Create a rectangular stock box Mesh from dimensions.

    The box occupies [origin_x, origin_x+width] x [origin_y, origin_y+height]
    x [origin_z, origin_z+depth]. Schema-validated Mesh.
    """
    from pymodeler.core.mesh import Mesh

    ox, oy, oz = float(origin_x), float(origin_y), float(origin_z)
    w, h, d = float(width), float(height), float(depth)
    verts = [
        [ox, oy, oz],
        [ox + w, oy, oz],
        [ox + w, oy + h, oz],
        [ox, oy + h, oz],
        [ox, oy, oz + d],
        [ox + w, oy, oz + d],
        [ox + w, oy + h, oz + d],
        [ox, oy + h, oz + d],
    ]
    faces = [
        [0, 3, 2, 1],  # bottom
        [4, 5, 6, 7],  # top
        [0, 1, 5, 4],  # front
        [2, 3, 7, 6],  # back
        [0, 4, 7, 3],  # left
        [1, 2, 6, 5],  # right
    ]
    return Mesh(vertices=verts, faces=faces, name=name)


def compute_residual_against_stock(
    stock: "Mesh",
    machined: "Mesh",
    name: str = "ResidualStock",
) -> dict:
    """Compute residual stock volume and mesh by Boolean cut of stock minus machined body.

    Uses mesh_boolean (trimesh + optional manifold3d/trueform). Falls back to
    AABB volume difference if the Boolean engine is unavailable or the cut fails.
    Returns a dict with mesh (or None), volume, method, notes, and component volumes.
    """
    from pymodeler.core.boolean import mesh_boolean, BooleanError, _approx_volume
    from pymodeler.core.mesh import Mesh

    def _aabb_volume(m: Mesh) -> float:
        if not getattr(m, "vertices", None):
            return 0.0
        try:
            mins, maxs = m.get_aabb()
            return abs(
                (maxs[0] - mins[0])
                * (maxs[1] - mins[1])
                * (maxs[2] - mins[2])
            )
        except Exception:
            return 0.0

    try:
        residual = mesh_boolean(stock, machined, "cut", name=name)
        if isinstance(residual, list):
            residual = next((m for m in residual if getattr(m, "faces", None)), residual[0] if residual else None)
        vol = _approx_volume(residual) if residual and getattr(residual, "faces", None) else 0.0
        notes = "Boolean cut residual (stock − machined body)"
        method = "boolean_cut"
        return {
            "mesh": residual,
            "volume": float(vol),
            "method": method,
            "notes": notes,
            "stock_volume": float(_approx_volume(stock)),
            "machined_volume": float(_approx_volume(machined)),
        }
    except (BooleanError, Exception) as exc:
        sv = _aabb_volume(stock)
        mv = _aabb_volume(machined)
        vol = max(0.0, sv - mv)
        notes = f"AABB volume difference fallback (Boolean failed: {type(exc).__name__}: {exc})"
        return {
            "mesh": None,
            "volume": float(vol),
            "method": "aabb_diff",
            "notes": notes,
            "stock_volume": float(sv),
            "machined_volume": float(mv),
        }


def extract_clearing_regions_from_mesh(mesh: "Mesh", tool_diameter: float = 0.0) -> list:
    """Split a residual Mesh into bodies and return 2D clearing rectangles (AABB projected).

    Each region is a dict with name, center (x,y), width, height suitable for rest-machining paths.
    Insets by tool_diameter so the tool center stays inside the residual volume.
    Returns empty list if no usable mesh.
    """
    from pymodeler.core.boolean import split_into_bodies
    if mesh is None or not getattr(mesh, "faces", None) or not mesh.vertices:
        return []
    try:
        bodies = split_into_bodies(mesh)
    except Exception:
        bodies = [mesh]
    regions = []
    tool_r = float(tool_diameter) / 2.0
    for i, body in enumerate(bodies):
        if not getattr(body, "vertices", None):
            continue
        try:
            mins, maxs = body.get_aabb()
        except Exception:
            continue
        w = float(maxs[0] - mins[0])
        h = float(maxs[1] - mins[1])
        if w < 1e-3 or h < 1e-3:
            continue
        cx = (mins[0] + maxs[0]) / 2.0
        cy = (mins[1] + maxs[1]) / 2.0
        # Clearable size after tool radius inset
        clear_w = max(w - float(tool_diameter), 0.1)
        clear_h = max(h - float(tool_diameter), 0.1)
        regions.append({
            "name": f"residual_body_{i}",
            "center": (round(cx, 6), round(cy, 6)),
            "width": round(clear_w, 6),
            "height": round(clear_h, 6),
            "min_z": round(float(mins[2]), 6),
            "max_z": round(float(maxs[2]), 6),
        })
    return regions


def attach_boolean_residual(job: "ToolpathJob", stock: "Mesh", machined: "Mesh") -> dict:
    """Compute Boolean residual (stock − machined) and attach clearing regions to the job.

    Stores residual_regions, residual_volume, residual_method in job.metadata so that
    ToolpathJob.generate() will emit paths targeting the actual residual bodies when
    rest_machining is enabled.
    Returns the full residual analysis dict.
    """
    result = compute_residual_against_stock(stock, machined)
    regions = []
    if result.get("mesh") is not None:
        regions = extract_clearing_regions_from_mesh(result["mesh"], job.tool_diameter)
    job.metadata["residual_regions"] = regions
    job.metadata["residual_volume"] = result.get("volume", 0.0)
    job.metadata["residual_method"] = result.get("method", "none")
    job.metadata["residual_notes"] = result.get("notes", "")
    # Keep rest_machining flag consistent
    if regions and not job.rest_machining:
        job.rest_machining = True
    return result



def _offset_polygon_inward(points: list, distance: float) -> list:
    """Simple inward offset for a closed polygon (works well for convex shapes).

    Returns a new list of [x, y] points. Uses angle bisectors scaled by distance.
    Falls back to a uniform shrink toward centroid if bisector math is unstable.
    """
    import math
    n = len(points)
    if n < 3 or distance <= 0:
        return list(points)

    # Signed area to determine orientation (positive = CCW)
    area2 = 0.0
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        area2 += x1 * y2 - x2 * y1
    is_ccw = area2 > 0

    offset_pts = []
    for i in range(n):
        prev = points[(i - 1) % n]
        curr = points[i]
        nxt = points[(i + 1) % n]

        # Edge vectors
        v1x, v1y = curr[0] - prev[0], curr[1] - prev[1]
        v2x, v2y = nxt[0] - curr[0], nxt[1] - curr[1]
        len1 = math.hypot(v1x, v1y) or 1.0
        len2 = math.hypot(v2x, v2y) or 1.0
        v1x, v1y = v1x / len1, v1y / len1
        v2x, v2y = v2x / len2, v2y / len2

        # Inward normals (rotate 90 degrees)
        if is_ccw:
            n1x, n1y = -v1y, v1x
            n2x, n2y = -v2y, v2x
        else:
            n1x, n1y = v1y, -v1x
            n2x, n2y = v2y, -v2x

        # Bisector
        bx, by = n1x + n2x, n1y + n2y
        blen = math.hypot(bx, by) or 1.0
        bx, by = bx / blen, by / blen

        # Scale so the perpendicular distance is approximately `distance`
        # (for 90° corners this is exact after correction; good enough for residual viz)
        cos_half = abs(n1x * bx + n1y * by) or 1.0
        scale = distance / max(cos_half, 0.2)
        offset_pts.append([curr[0] + bx * scale, curr[1] + by * scale])

    return offset_pts


def compute_nonrect_residual_mesh(
    profile_points: list,
    depth: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> dict:
    """Build a residual mesh for a non-rectangular profile by inward offset + extrusion.

    The residual distance is (previous_tool_diameter - current_tool_diameter) / 2.
    Offsets the closed profile inward and extrudes a prism of the given depth.
    Method is "pure_offset_prisms" (Boolean stock-minus-swept is reserved for a later
    trueform/manifold path).

    Returns dict with mesh (or None), method, offset_profile, residual_area, notes.
    """
    from pymodeler.core.mesh import Mesh

    pts = [[float(p[0]), float(p[1])] for p in (profile_points or [])]
    if len(pts) < 3:
        return {
            "mesh": None,
            "method": "none",
            "offset_profile": [],
            "residual_area": 0.0,
            "notes": "Profile needs at least 3 points for non-rect residual",
        }

    prev = float(previous_tool_diameter)
    curr = float(current_tool_diameter)
    if prev <= curr or prev <= 0:
        return {
            "mesh": None,
            "method": "none",
            "offset_profile": list(pts),
            "residual_area": 0.0,
            "notes": "No residual – previous tool not larger than current",
        }

    offset_dist = (prev - curr) / 2.0
    offset_profile = _offset_polygon_inward(pts, offset_dist)

    # Rough area of residual band (original area - offset area); use shoelace
    def _shoelace(poly):
        a = 0.0
        m = len(poly)
        for i in range(m):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % m]
            a += x1 * y2 - x2 * y1
        return abs(a) * 0.5

    residual_area = max(0.0, _shoelace(pts) - _shoelace(offset_profile))
    if residual_area < 1e-4:
        residual_area = offset_dist * sum(
            math.hypot(pts[(i+1)%len(pts)][0] - pts[i][0],
                       pts[(i+1)%len(pts)][1] - pts[i][1])
            for i in range(len(pts))
        )

    # Extrude offset profile into a prism (bottom + top + sides)
    n = len(offset_profile)
    verts = []
    for z in (0.0, float(depth)):
        for p in offset_profile:
            verts.append([p[0], p[1], z])

    faces = []
    # bottom (0..n-1) and top (n..2n-1)
    if n >= 3:
        # fan from first vertex for simplicity (valid for convex)
        for i in range(1, n - 1):
            faces.append([0, i, i + 1])                 # bottom
            faces.append([n, n + i + 1, n + i])         # top (reversed)
        # sides
        for i in range(n):
            j = (i + 1) % n
            faces.append([i, j, n + j, n + i])

    mesh = Mesh(vertices=verts, faces=faces, name="NonRectResidual")
    notes = (
        f"Profile offset residual prism (offset {offset_dist:.3f} from Ø{prev:.2f}→Ø{curr:.2f})"
    )
    return {
        "mesh": mesh,
        "method": "pure_offset_prisms",
        "offset_profile": offset_profile,
        "residual_area": residual_area,
        "notes": notes,
        "volume_estimate": residual_area * float(depth),
    }
