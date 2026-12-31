"""Sketch profile CAM helpers: segment extraction, offset, and G-code generation.

Split out of sketch.py / toolpath.py for a clean, testable manufacturing path.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, TYPE_CHECKING

if TYPE_CHECKING:
    from .sketch import Sketch


def extract_profile_segments(sketch: "Sketch") -> List[dict]:
    """Extract ordered segment lists (lines + arcs) suitable for CAM profile toolpaths.

    Returns a list of profile dicts with segments (line/arc) and closed flag.
    """
    import math
    from collections import defaultdict

    if not sketch or not getattr(sketch, "entities", None):
        return []

    points = {e["id"]: e for e in sketch.entities if e["type"] == "point"}
    lines = [e for e in sketch.entities if e["type"] == "line" and not e.get("construction")]
    arcs = [e for e in sketch.entities if e["type"] == "arc" and not e.get("construction")]

    def pt_coords(pid: str):
        p = points.get(pid)
        if not p:
            return None
        return (float(p["x"]), float(p["y"]))

    def arc_endpoints(arc: dict):
        c = points.get(arc["center"])
        if not c:
            return None, None, None
        cx, cy = float(c["x"]), float(c["y"])
        r = float(arc["radius"])
        sa = math.radians(float(arc["start_angle"]))
        ea = math.radians(float(arc["end_angle"]))
        start = (cx + r * math.cos(sa), cy + r * math.sin(sa))
        end = (cx + r * math.cos(ea), cy + r * math.sin(ea))
        return start, end, (cx, cy)

    profiles: List[dict] = []

    for arc in arcs:
        start, end, center = arc_endpoints(arc)
        if start is None:
            continue
        segs = [{
            "type": "arc",
            "center": center,
            "radius": float(arc["radius"]),
            "start": start,
            "end": end,
            "start_angle": float(arc["start_angle"]),
            "end_angle": float(arc["end_angle"]),
        }]
        tol = 1e-3
        for ln in lines:
            a = pt_coords(ln["start_point"])
            b = pt_coords(ln["end_point"])
            if a is None or b is None:
                continue
            touches = (
                math.hypot(a[0] - start[0], a[1] - start[1]) < tol
                or math.hypot(a[0] - end[0], a[1] - end[1]) < tol
                or math.hypot(b[0] - start[0], b[1] - start[1]) < tol
                or math.hypot(b[0] - end[0], b[1] - end[1]) < tol
            )
            if touches:
                segs.append({"type": "line", "start": a, "end": b})
        profiles.append({"type": "segments", "segments": segs, "closed": False})

    adj: Dict[str, List[str]] = defaultdict(list)
    for ln in lines:
        a, b = ln["start_point"], ln["end_point"]
        if a in points and b in points:
            adj[a].append(b)
            adj[b].append(a)

    visited_edges = set()

    def edge_key(u, v):
        return tuple(sorted((u, v)))

    for start_id in list(adj.keys()):
        for nxt in adj[start_id]:
            ek = edge_key(start_id, nxt)
            if ek in visited_edges:
                continue
            path = [start_id]
            prev, cur = start_id, nxt
            visited_edges.add(ek)
            safety = 0
            while cur != start_id and safety < 1000:
                safety += 1
                path.append(cur)
                neighbors = [n for n in adj[cur] if edge_key(cur, n) not in visited_edges or n == start_id]
                if not neighbors:
                    break
                chosen = None
                for n in neighbors:
                    if n == start_id and len(path) >= 3:
                        chosen = n
                        break
                if chosen is None:
                    for n in neighbors:
                        if edge_key(cur, n) not in visited_edges:
                            chosen = n
                            break
                if chosen is None:
                    break
                visited_edges.add(edge_key(cur, chosen))
                prev, cur = cur, chosen
            if cur == start_id and len(path) >= 3:
                segs = []
                for i in range(len(path)):
                    a = path[i]
                    b = path[(i + 1) % len(path)]
                    ca, cb = pt_coords(a), pt_coords(b)
                    if ca and cb:
                        segs.append({"type": "line", "start": ca, "end": cb})
                if segs:
                    profiles.append({"type": "segments", "segments": segs, "closed": True})

    if not profiles and lines:
        segs = []
        for ln in lines:
            a = pt_coords(ln["start_point"])
            b = pt_coords(ln["end_point"])
            if a and b:
                segs.append({"type": "line", "start": a, "end": b})
        if segs:
            profiles.append({"type": "segments", "segments": segs, "closed": False})

    return profiles


def offset_profile_segments(segments: List[dict], offset: float) -> List[dict]:
    """Parallel-offset line/arc segments by *offset* (positive = left of direction)."""
    import math
    if abs(offset) < 1e-12:
        return [dict(s) for s in segments]

    out: List[dict] = []
    for s in segments:
        if s.get("type") == "line":
            x1, y1 = float(s["start"][0]), float(s["start"][1])
            x2, y2 = float(s["end"][0]), float(s["end"][1])
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / length, dx / length
            out.append({
                "type": "line",
                "start": (x1 + nx * offset, y1 + ny * offset),
                "end": (x2 + nx * offset, y2 + ny * offset),
            })
        elif s.get("type") == "arc":
            cx, cy = float(s["center"][0]), float(s["center"][1])
            r = float(s["radius"])
            sa = float(s.get("start_angle", 0.0))
            ea = float(s.get("end_angle", 0.0))
            new_r = max(0.01, r + offset)
            sa_r = math.radians(sa)
            ea_r = math.radians(ea)
            start = (cx + new_r * math.cos(sa_r), cy + new_r * math.sin(sa_r))
            end = (cx + new_r * math.cos(ea_r), cy + new_r * math.sin(ea_r))
            out.append({
                "type": "arc",
                "center": (cx, cy),
                "radius": new_r,
                "start": start,
                "end": end,
                "start_angle": sa,
                "end_angle": ea,
            })
        else:
            out.append(dict(s))
    return out


def _fmt_arc_move(cmd, x, y, center, start, feed, arc_format="R", radius=0.0):
    if arc_format.upper() == "IJK":
        i = center[0] - start[0]
        j = center[1] - start[1]
        return f"{cmd} X{x:.3f} Y{y:.3f} I{i:.3f} J{j:.3f} F{feed:.1f}"
    r = radius if radius > 0 else max(0.01, ((center[0] - start[0]) ** 2 + (center[1] - start[1]) ** 2) ** 0.5)
    return f"{cmd} X{x:.3f} Y{y:.3f} R{r:.3f} F{feed:.1f}"


def _lead_arc(end_pt, tangent, radius, sweep_deg, side="left", incoming=True):
    import math
    tx, ty = tangent
    length = math.hypot(tx, ty) or 1.0
    tx, ty = tx / length, ty / length
    nx, ny = -ty, tx
    if side == "right":
        nx, ny = -nx, -ny
    cx = end_pt[0] + nx * radius
    cy = end_pt[1] + ny * radius
    rx, ry = end_pt[0] - cx, end_pt[1] - cy
    ang = math.atan2(ry, rx)
    sweep = math.radians(abs(sweep_deg))
    free_ang = ang - sweep if incoming else ang + sweep
    free = (cx + radius * math.cos(free_ang), cy + radius * math.sin(free_ang))
    return free, (cx, cy), "G03"


def generate_sketch_profile_gcode(
    sketch,
    depth: float = 1.0,
    tool_diameter: float = 6.0,
    feed: float = 500.0,
    plunge_feed: float = 150.0,
    safe_z: float = 5.0,
    spindle_speed: int = 12000,
    offset: float = 0.0,
    lead_in_radius: float = 0.0,
    lead_in_sweep: float = 90.0,
    lead_out_radius: float = 0.0,
    lead_out_sweep: float = 90.0,
    lead_arc_cmd: str = "G03",
    arc_format: str = "R",
    unit: str = "mm",
) -> str:
    """Generate 2.5D profile G-code from a Sketch (lines + arcs)."""
    lines: List[str] = []
    lines.append("(PyModeler Sketch Profile Toolpath)")
    lines.append("G21" if unit == "mm" else "G20")
    lines.append("G90")
    lines.append(f"S{spindle_speed} M03")
    lines.append(f"G00 Z{safe_z:.3f}")

    profiles = extract_profile_segments(sketch)
    if not profiles:
        lines.append("(no profiles found)")
        lines.append("M05")
        lines.append("M30")
        return "\n".join(lines) + "\n"

    for profile in profiles:
        segs = list(profile.get("segments") or [])
        if abs(offset) > 1e-12:
            segs = offset_profile_segments(segs, offset)
        if not segs:
            continue

        first = segs[0]
        if first["type"] == "line":
            start_pt = (float(first["start"][0]), float(first["start"][1]))
            tangent = (
                float(first["end"][0]) - float(first["start"][0]),
                float(first["end"][1]) - float(first["start"][1]),
            )
        else:
            start_pt = (float(first["start"][0]), float(first["start"][1]))
            cx, cy = float(first["center"][0]), float(first["center"][1])
            rx, ry = start_pt[0] - cx, start_pt[1] - cy
            tangent = (-ry, rx)

        if lead_in_radius and lead_in_radius > 0:
            free, center, _ = _lead_arc(start_pt, tangent, lead_in_radius, lead_in_sweep, side="left", incoming=True)
            lines.append(f"G00 X{free[0]:.3f} Y{free[1]:.3f}")
            lines.append(f"G01 Z{-float(depth):.3f} F{plunge_feed:.1f}")
            lines.append(_fmt_arc_move(lead_arc_cmd, start_pt[0], start_pt[1], center, free, feed, arc_format=arc_format, radius=lead_in_radius))
        else:
            lines.append(f"G00 X{start_pt[0]:.3f} Y{start_pt[1]:.3f}")
            lines.append(f"G01 Z{-float(depth):.3f} F{plunge_feed:.1f}")

        cur = start_pt
        for s in segs:
            if s["type"] == "line":
                x2, y2 = float(s["end"][0]), float(s["end"][1])
                lines.append(f"G01 X{x2:.3f} Y{y2:.3f} F{feed:.1f}")
                cur = (x2, y2)
            elif s["type"] == "arc":
                x2, y2 = float(s["end"][0]), float(s["end"][1])
                center = (float(s["center"][0]), float(s["center"][1]))
                r = float(s["radius"])
                lines.append(_fmt_arc_move("G03", x2, y2, center, cur, feed, arc_format=arc_format, radius=r))
                cur = (x2, y2)

        if lead_out_radius and lead_out_radius > 0:
            last = segs[-1]
            if last["type"] == "line":
                end_pt = (float(last["end"][0]), float(last["end"][1]))
                tangent = (
                    float(last["end"][0]) - float(last["start"][0]),
                    float(last["end"][1]) - float(last["start"][1]),
                )
            else:
                end_pt = (float(last["end"][0]), float(last["end"][1]))
                cx, cy = float(last["center"][0]), float(last["center"][1])
                rx, ry = end_pt[0] - cx, end_pt[1] - cy
                tangent = (-ry, rx)
            free, center, _ = _lead_arc(end_pt, tangent, lead_out_radius, lead_out_sweep, side="left", incoming=False)
            lines.append(_fmt_arc_move(lead_arc_cmd, free[0], free[1], center, end_pt, feed, arc_format=arc_format, radius=lead_out_radius))

        lines.append(f"G00 Z{safe_z:.3f}")

    lines.append("M05")
    lines.append("M30")
    return "\n".join(lines) + "\n"
