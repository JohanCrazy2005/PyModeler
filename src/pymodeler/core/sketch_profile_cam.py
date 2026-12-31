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


def profile_signed_area(segments: List[dict]) -> float:
    """Return signed area of a (mostly) closed profile via the shoelace formula.

    Positive area indicates counter-clockwise (CCW) winding for typical outer contours.
    Uses the start point of each segment (plus the final end for open chains).
    """
    if not segments:
        return 0.0
    pts = []
    for s in segments:
        if "start" in s:
            pts.append((float(s["start"][0]), float(s["start"][1])))
    if segments and "end" in segments[-1]:
        last = (float(segments[-1]["end"][0]), float(segments[-1]["end"][1]))
        if not pts or abs(last[0] - pts[0][0]) > 1e-6 or abs(last[1] - pts[0][1]) > 1e-6:
            pts.append(last)
    if len(pts) < 3:
        return 0.0
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return area * 0.5


def offset_profile_segments(
    segments: List[dict],
    offset: float,
    join: str = "miter",
    closed: bool = False,
) -> List[dict]:
    """Parallel-offset line/arc segments by *offset* (positive = left of direction).

    *join* controls corner treatment:
      - "miter": extend/trim consecutive offset segments to their intersection (default).
      - "bevel": leave a straight connection between offset endpoints (previous simple behavior).
      - "round": insert a circular arc of radius |offset| at the original corner.
    *closed* wraps the join from last segment back to first.
    """
    import math
    if abs(offset) < 1e-12 or not segments:
        return [dict(s) for s in segments]

    def _offset_one(s: dict) -> dict:
        if s.get("type") == "line":
            x1, y1 = float(s["start"][0]), float(s["start"][1])
            x2, y2 = float(s["end"][0]), float(s["end"][1])
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / length, dx / length
            return {
                "type": "line",
                "start": (x1 + nx * offset, y1 + ny * offset),
                "end": (x2 + nx * offset, y2 + ny * offset),
                "_dir": (dx / length, dy / length),
                "_normal": (nx, ny),
                "_orig_end": (x2, y2),
            }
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
            return {
                "type": "arc",
                "center": (cx, cy),
                "radius": new_r,
                "start": start,
                "end": end,
                "start_angle": sa,
                "end_angle": ea,
                "_orig_end": end,  # approximate; full original not stored
            }
        return dict(s)

    raw = [_offset_one(s) for s in segments]
    n = len(raw)
    if n < 2 or join not in ("miter", "round"):
        # strip private keys and return
        return [{k: v for k, v in s.items() if not k.startswith("_")} for s in raw]

    def _line_dir(s: dict):
        return s.get("_dir") or (
            float(s["end"][0]) - float(s["start"][0]),
            float(s["end"][1]) - float(s["start"][1]),
        )

    def _intersect_lines(s_a: dict, s_b: dict):
        if s_a.get("type") != "line" or s_b.get("type") != "line":
            return None
        p1 = s_a["start"]
        d1 = _line_dir(s_a)
        p2 = s_b["start"]
        d2 = _line_dir(s_b)
        cross = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(cross) < 1e-9:
            return None  # parallel
        dp = (p2[0] - p1[0], p2[1] - p1[1])
        t = (dp[0] * d2[1] - dp[1] * d2[0]) / cross
        return (p1[0] + t * d1[0], p1[1] + t * d1[1])

    # Build joined list
    out: List[dict] = []
    for i in range(n):
        curr = {k: v for k, v in raw[i].items() if not k.startswith("_")}
        nxt_idx = (i + 1) % n if closed else i + 1
        if not closed and i == n - 1:
            out.append(curr)
            break
        nxt = raw[nxt_idx]
        if join == "miter":
            ip = _intersect_lines(raw[i], nxt)
            if ip is not None:
                curr["end"] = ip
                # Mutate the next start when we emit it (store for next iteration)
                raw[nxt_idx]["start"] = ip
            out.append(curr)
        elif join == "round":
            # Keep current end as-is; insert a fillet arc of radius |offset|
            # centered at the original corner (approx using current end for pure lines).
            out.append(curr)
            r_join = abs(offset)
            if r_join > 1e-6 and curr.get("type") == "line" and nxt.get("type") == "line":
                # Simple round join: arc from curr.end to nxt.start, radius |offset|
                # Center is offset from original corner; approximate with midpoint of the two ends.
                p_from = curr["end"]
                p_to = nxt["start"]
                # Use the original corner as center for the fillet when possible
                orig_corner = raw[i].get("_orig_end") or p_from
                # Direction to decide sweep
                mid = ((p_from[0] + p_to[0]) / 2, (p_from[1] + p_to[1]) / 2)
                # Emit a short arc segment
                out.append({
                    "type": "arc",
                    "center": orig_corner,
                    "radius": r_join,
                    "start": p_from,
                    "end": p_to,
                    "start_angle": math.degrees(math.atan2(p_from[1] - orig_corner[1], p_from[0] - orig_corner[0])),
                    "end_angle": math.degrees(math.atan2(p_to[1] - orig_corner[1], p_to[0] - orig_corner[0])),
                })
        else:
            out.append(curr)

    # For closed profiles the wrap-around join may have updated raw[0]["start"]
    # after we already emitted the first segment. Patch it if needed.
    if closed and join == "miter" and out:
        # Recompute last-to-first intersection and apply to both ends
        ip = _intersect_lines(raw[-1], raw[0])
        if ip is not None:
            out[-1]["end"] = ip
            out[0]["start"] = ip

    # Final cleanup of private keys on remaining
    cleaned = []
    for s in out:
        cleaned.append({k: v for k, v in s.items() if not k.startswith("_")})
    return cleaned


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
    join: str = "miter",
    compensation: str = "left",
) -> str:
    """Generate 2.5D profile G-code from a Sketch (lines + arcs).

    *join* is forwarded to offset_profile_segments when an offset is applied
    ("miter", "bevel", or "round").

    *compensation* selects the side of the offset relative to travel direction
    and profile winding (for climb vs conventional):
      - "left" (default): positive *offset* moves the tool to the left of travel
        (same as historical behavior).
      - "right": positive *offset* moves the tool to the right of travel
        (equivalent to negating the offset).
      - "climb": for closed profiles, choose the side so that (with M03 spindle)
        the tool is on the outside of a typical external contour in climb orientation.
        Positive-area (CCW) profiles receive a negated offset.
      - "conventional": opposite of climb.
    Open profiles ignore winding and fall back to left/right.
    """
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
        is_closed = bool(profile.get("closed"))
        effective_offset = float(offset)
        if compensation == "right":
            effective_offset = -effective_offset
        elif compensation in ("climb", "conventional") and is_closed and segs:
            area = profile_signed_area(segs)
            # Positive area ≈ CCW. For climb (M03) on an external contour we want
            # the tool outside; for a CCW path that means right-side offset.
            if compensation == "climb":
                if area > 0:
                    effective_offset = -abs(effective_offset) if effective_offset else 0.0
                # else leave positive (already left, which is outside for CW)
            else:  # conventional
                if area > 0:
                    # keep or force left (inside for CCW external → conventional)
                    pass
                else:
                    effective_offset = -abs(effective_offset) if effective_offset else 0.0
        if abs(effective_offset) > 1e-12:
            segs = offset_profile_segments(segs, effective_offset, join=join, closed=is_closed)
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
