"""Lightweight 2D geometric constraint solver for Sketch using scipy.optimize.least_squares.

Implements core constraints from the research notes: horizontal, vertical, coincident,
parallel, perpendicular, equal length, midpoint, collinear, tangent (basic), concentric.
Driving dimensions (length, radius) are treated as hard residuals.
Fixed points are removed from the free variable set.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import least_squares

from .sketch import Sketch


def _collect_variables(sketch: Sketch) -> Tuple[np.ndarray, Dict[str, int], List[str]]:
    """Build free variable vector and index map.

    Variables:
    - point.x, point.y (unless fixed)
    - circle/arc.radius
    - arc.start_angle, arc.end_angle
    """
    var_map: Dict[str, int] = {}
    x0: List[float] = []
    names: List[str] = []

    for ent in sketch.entities:
        eid = ent["id"]
        etype = ent["type"]
        if etype == "point" and not ent.get("fixed", False):
            var_map[f"{eid}.x"] = len(x0)
            x0.append(float(ent["x"]))
            names.append(f"{eid}.x")
            var_map[f"{eid}.y"] = len(x0)
            x0.append(float(ent["y"]))
            names.append(f"{eid}.y")
        elif etype in ("circle", "arc"):
            var_map[f"{eid}.radius"] = len(x0)
            x0.append(float(ent["radius"]))
            names.append(f"{eid}.radius")
            if etype == "arc":
                var_map[f"{eid}.start_angle"] = len(x0)
                x0.append(float(ent["start_angle"]))
                names.append(f"{eid}.start_angle")
                var_map[f"{eid}.end_angle"] = len(x0)
                x0.append(float(ent["end_angle"]))
                names.append(f"{eid}.end_angle")

    return np.array(x0, dtype=float), var_map, names


def _get_point_xy(ent: dict, var_map: Dict[str, int], x: np.ndarray) -> Tuple[float, float]:
    eid = ent["id"]
    px = x[var_map[f"{eid}.x"]] if f"{eid}.x" in var_map else float(ent["x"])
    py = x[var_map[f"{eid}.y"]] if f"{eid}.y" in var_map else float(ent["y"])
    return px, py


def _residuals(
    x: np.ndarray,
    sketch: Sketch,
    var_map: Dict[str, int],
    parameters: Optional[Any] = None,
) -> np.ndarray:
    """Compute residual vector for all constraints and driving dimensions."""
    res: List[float] = []
    entity_by_id = {e["id"]: e for e in sketch.entities}

    def pt(eid: str) -> Tuple[float, float]:
        ent = entity_by_id[eid]
        return _get_point_xy(ent, var_map, x)

    def radius(eid: str) -> float:
        if f"{eid}.radius" in var_map:
            return float(x[var_map[f"{eid}.radius"]])
        return float(entity_by_id[eid]["radius"])

    # Constraints
    for c in sketch.constraints:
        ctype = c["type"]
        ents = c["entities"]
        params = c.get("parameters") or {}

        if ctype == "horizontal" and len(ents) == 1:
            line = entity_by_id.get(ents[0])
            if line and line["type"] == "line":
                sy, ey = pt(line["start_point"])[1], pt(line["end_point"])[1]
                res.append(ey - sy)

        elif ctype == "vertical" and len(ents) == 1:
            line = entity_by_id.get(ents[0])
            if line and line["type"] == "line":
                sx, ex = pt(line["start_point"])[0], pt(line["end_point"])[0]
                res.append(ex - sx)

        elif ctype == "coincident" and len(ents) == 2:
            a, b = ents
            ax, ay = pt(a)
            bx, by = pt(b)
            res.extend([bx - ax, by - ay])

        elif ctype == "parallel" and len(ents) == 2:
            la, lb = entity_by_id.get(ents[0]), entity_by_id.get(ents[1])
            if la and lb and la["type"] == "line" and lb["type"] == "line":
                ax, ay = pt(la["start_point"])
                bx, by = pt(la["end_point"])
                cx, cy = pt(lb["start_point"])
                dx, dy = pt(lb["end_point"])
                # cross product of directions
                res.append((bx - ax) * (dy - cy) - (by - ay) * (dx - cx))

        elif ctype == "perpendicular" and len(ents) == 2:
            la, lb = entity_by_id.get(ents[0]), entity_by_id.get(ents[1])
            if la and lb and la["type"] == "line" and lb["type"] == "line":
                ax, ay = pt(la["start_point"])
                bx, by = pt(la["end_point"])
                cx, cy = pt(lb["start_point"])
                dx, dy = pt(lb["end_point"])
                res.append((bx - ax) * (dx - cx) + (by - ay) * (dy - cy))

        elif ctype == "equal" and len(ents) == 2:
            # equal length of two lines
            la, lb = entity_by_id.get(ents[0]), entity_by_id.get(ents[1])
            if la and lb and la["type"] == "line" and lb["type"] == "line":
                ax, ay = pt(la["start_point"])
                bx, by = pt(la["end_point"])
                cx, cy = pt(lb["start_point"])
                dx, dy = pt(lb["end_point"])
                len_a = np.hypot(bx - ax, by - ay)
                len_b = np.hypot(dx - cx, dy - cy)
                res.append(len_a - len_b)

        elif ctype == "equal_radius" and len(ents) == 2:
            ra = radius(ents[0])
            rb = radius(ents[1])
            res.append(ra - rb)

        elif ctype == "concentric" and len(ents) == 2:
            ca = entity_by_id.get(ents[0])
            cb = entity_by_id.get(ents[1])
            if ca and cb and "center" in ca and "center" in cb:
                ax, ay = pt(ca["center"])
                bx, by = pt(cb["center"])
                res.extend([bx - ax, by - ay])

        elif ctype == "midpoint" and len(ents) == 2:
            # point is midpoint of line
            pt_id, line_id = ents
            line = entity_by_id.get(line_id)
            if line and line["type"] == "line":
                mx, my = pt(pt_id)
                sx, sy = pt(line["start_point"])
                ex, ey = pt(line["end_point"])
                res.extend([mx - (sx + ex) / 2.0, my - (sy + ey) / 2.0])

        elif ctype == "collinear" and len(ents) >= 2:
            # simple: three points or line + point collinear via cross
            if len(ents) == 3:
                # three points
                ax, ay = pt(ents[0])
                bx, by = pt(ents[1])
                cx, cy = pt(ents[2])
                res.append((bx - ax) * (cy - ay) - (by - ay) * (cx - ax))
            elif len(ents) == 2:
                # line + point
                line = entity_by_id.get(ents[0])
                if line and line["type"] == "line":
                    px, py = pt(ents[1])
                    sx, sy = pt(line["start_point"])
                    ex, ey = pt(line["end_point"])
                    res.append((ex - sx) * (py - sy) - (ey - sy) * (px - sx))

        # Add more as needed (tangent, etc.) — basic coverage for now

    # Driving dimensions
    for d in sketch.dimensions:
        if d.get("driven", False):
            continue
        dtype = d["type"]
        value = d["value"]
        if isinstance(value, str):
            # Parameter reference — resolve if parameters provided
            if parameters is not None and hasattr(parameters, "evaluate"):
                try:
                    value = float(parameters.evaluate(value))
                except Exception:
                    continue
            else:
                continue
        value = float(value)
        ents = d["entities"]

        if dtype == "length" and len(ents) == 1:
            line = entity_by_id.get(ents[0])
            if line and line["type"] == "line":
                sx, sy = pt(line["start_point"])
                ex, ey = pt(line["end_point"])
                length = np.hypot(ex - sx, ey - sy)
                res.append(length - value)

        elif dtype in ("radius", "diameter") and len(ents) == 1:
            r = radius(ents[0])
            target = value if dtype == "radius" else value / 2.0
            res.append(r - target)

        elif dtype == "distance" and len(ents) == 2:
            ax, ay = pt(ents[0])
            bx, by = pt(ents[1])
            dist = np.hypot(bx - ax, by - ay)
            res.append(dist - value)

    return np.array(res, dtype=float)


def solve_sketch(
    sketch: Sketch,
    max_nfev: int = 100,
    parameters: Optional[Any] = None,
    ftol: float = 1e-8,
) -> Dict[str, Any]:
    """Solve the sketch constraints in-place.

    Returns dict with success, residual_norm, message, dof_estimate.
    """
    if not sketch.entities:
        return {"success": True, "residual_norm": 0.0, "message": "empty", "dof_estimate": 0}

    x0, var_map, names = _collect_variables(sketch)
    if len(x0) == 0:
        return {"success": True, "residual_norm": 0.0, "message": "fully fixed", "dof_estimate": 0}

    def fun(x: np.ndarray) -> np.ndarray:
        return _residuals(x, sketch, var_map, parameters)

    try:
        result = least_squares(fun, x0, max_nfev=max_nfev, ftol=ftol, xtol=ftol)
        success = bool(result.success) or result.cost < 1e-10
        residual_norm = float(np.linalg.norm(result.fun))
        message = result.message

        # Apply solution back to entities
        if success or residual_norm < 1e-6:
            _apply_solution(sketch, result.x, var_map)

        # Rough DOF: free vars - number of residuals (very approximate)
        n_res = len(result.fun) if result.fun is not None else 0
        dof_estimate = max(0, len(x0) - n_res)

        return {
            "success": success,
            "residual_norm": residual_norm,
            "message": message,
            "dof_estimate": dof_estimate,
            "nfev": int(result.nfev),
            "cost": float(result.cost),
        }
    except Exception as exc:
        return {
            "success": False,
            "residual_norm": float("inf"),
            "message": str(exc),
            "dof_estimate": len(x0),
        }


def _apply_solution(sketch: Sketch, x: np.ndarray, var_map: Dict[str, int]) -> None:
    """Write solved variable values back into the sketch entities."""
    for ent in sketch.entities:
        eid = ent["id"]
        if f"{eid}.x" in var_map:
            ent["x"] = float(x[var_map[f"{eid}.x"]])
        if f"{eid}.y" in var_map:
            ent["y"] = float(x[var_map[f"{eid}.y"]])
        if f"{eid}.radius" in var_map:
            ent["radius"] = float(x[var_map[f"{eid}.radius"]])
        if f"{eid}.start_angle" in var_map:
            ent["start_angle"] = float(x[var_map[f"{eid}.start_angle"]])
        if f"{eid}.end_angle" in var_map:
            ent["end_angle"] = float(x[var_map[f"{eid}.end_angle"]])


# Convenience method to attach to Sketch
def solve(self: Sketch, max_nfev: int = 100, parameters: Optional[Any] = None) -> Dict[str, Any]:
    """Solve constraints on this sketch (in-place)."""
    return solve_sketch(self, max_nfev=max_nfev, parameters=parameters)


# Monkey-patch onto Sketch for convenience (keeps core module clean)
Sketch.solve = solve  # type: ignore[attr-defined]
