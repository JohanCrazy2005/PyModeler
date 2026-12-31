"""Profile offset side selection: climb / conventional / left / right."""
from __future__ import annotations

from typing import Dict, List, Tuple

def profile_signed_area(segments: List[dict]) -> float:
    """Shoelace signed area of a polyline/polygon from segment endpoints.

    Positive => counter-clockwise (CCW) when viewed in the XY plane.
    Uses each segment start; for closed profiles the last end reconnects.
    """
    if not segments:
        return 0.0
    pts = []
    for s in segments:
        if "start" in s:
            pts.append((float(s["start"][0]), float(s["start"][1])))
    # close with last end if different from first
    last = segments[-1]
    if "end" in last:
        end = (float(last["end"][0]), float(last["end"][1]))
        if not pts or abs(end[0] - pts[0][0]) > 1e-9 or abs(end[1] - pts[0][1]) > 1e-9:
            pts.append(end)
    n = len(pts)
    if n < 3:
        return 0.0
    area = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return area * 0.5


def reverse_profile_segments(segments: List[dict]) -> List[dict]:
    """Reverse travel direction of a segment list (order + start/end swap)."""
    import math
    out: List[dict] = []
    for s in reversed(segments):
        s = dict(s)
        if s.get("type") == "line":
            s["start"], s["end"] = s["end"], s["start"]
        elif s.get("type") == "arc":
            s["start"], s["end"] = s["end"], s["start"]
            sa = float(s.get("start_angle", 0.0))
            ea = float(s.get("end_angle", 0.0))
            s["start_angle"], s["end_angle"] = ea, sa
        out.append(s)
    return out


def resolve_offset_side(
    segments: List[dict],
    offset: float,
    side: str = "left",
    closed: bool = False,
) -> tuple:
    """Resolve milling side into (segments, signed_offset).

    *side*:
      - "left" (default): positive *offset* moves to the left of travel direction.
      - "right": positive *offset* moves to the right of travel (negates the signed offset).
      - "climb": closed profiles are normalized to CCW travel; offset keeps the left-of-travel
        meaning of its sign (positive = left / expanding a CCW loop).
      - "conventional": closed profiles normalized to CCW; offset is applied to the right of
        travel (sign flipped vs left).

    Open paths: climb behaves like left; conventional behaves like right.
    Returns (possibly_reversed_segments, signed_offset).
    """
    side_n = (side or "left").lower().strip()
    segs = list(segments)
    signed = float(offset)

    if side_n in ("climb", "conventional") and closed and len(segs) >= 3:
        if profile_signed_area(segs) < 0:
            segs = reverse_profile_segments(segs)

    if side_n in ("right", "conventional"):
        signed = -signed
    # left / climb: keep signed as-is (after optional CCW normalize)

    return segs, signed
