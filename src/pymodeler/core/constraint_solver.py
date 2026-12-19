"""Lightweight geometric constraint solver for PyModeler sketches.

Uses a Gauss-Newton style iteration with numerical Jacobian (numpy only).
Supports horizontal, vertical, coincident (incl. arc endpoints via parameters),
parallel, perpendicular, equal, tangent (line-circle + circle-circle external/internal),
concentric, equal_radius, midpoint, collinear, symmetric, equal_distance, offset, fixed, plus driving dimensions.
Reports residual norms, Jacobian rank, DOF status, and candidate redundant
constraints via greedy maximal independent-set residual pruning (QR/null-space style).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .sketch import Sketch


def _resolve_value(value: Any, parameters: Optional[Any]) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    if parameters is None:
        raise ValueError(f"String dimension value {value!r} requires a ParameterStore")
    if hasattr(parameters, "evaluate_expression"):
        return float(parameters.evaluate_expression(str(value)))
    raise ValueError("parameters object must provide evaluate_expression")


def _entity_map(sketch: Sketch) -> Dict[str, dict]:
    return {e["id"]: e for e in sketch.entities}


def _is_fixed_point(ent: dict) -> bool:
    return bool(ent.get("fixed", False))


def _collect_variables(sketch: Sketch, ent_map: Dict[str, dict]) -> Tuple[List[Tuple[str, str, str]], Dict[str, float]]:
    """Return list of (kind, entity_id, attr) and initial values dict keyed by var index name."""
    variables: List[Tuple[str, str, str]] = []
    initial: Dict[str, float] = {}

    for eid, ent in ent_map.items():
        if ent["type"] == "point" and not _is_fixed_point(ent):
            variables.append(("point", eid, "x"))
            variables.append(("point", eid, "y"))
            initial[f"point:{eid}:x"] = float(ent["x"])
            initial[f"point:{eid}:y"] = float(ent["y"])
        elif ent["type"] in ("circle", "arc"):
            variables.append(("radius", eid, "radius"))
            initial[f"radius:{eid}:radius"] = float(ent["radius"])
            if ent["type"] == "arc":
                variables.append(("angle", eid, "start_angle"))
                variables.append(("angle", eid, "end_angle"))
                initial[f"angle:{eid}:start_angle"] = float(ent["start_angle"])
                initial[f"angle:{eid}:end_angle"] = float(ent["end_angle"])

    return variables, initial


def _arc_endpoint(cx: float, cy: float, r: float, ang_deg: float) -> Tuple[float, float]:
    rad = math.radians(ang_deg)
    return cx + r * math.cos(rad), cy + r * math.sin(rad)


def _get_point_coords(ent_map: Dict[str, dict], eid: str) -> Tuple[float, float]:
    ent = ent_map[eid]
    return float(ent["x"]), float(ent["y"])


def _line_vector(ent_map: Dict[str, dict], line_id: str) -> Tuple[float, float, float, float]:
    """Return (sx, sy, dx, dy) where (dx, dy) is the direction vector."""
    line = ent_map[line_id]
    sx, sy = _get_point_coords(ent_map, line["start_point"])
    ex, ey = _get_point_coords(ent_map, line["end_point"])
    return sx, sy, ex - sx, ey - sy


def _compute_residuals(
    sketch: Sketch,
    variables: List[Tuple[str, str, str]],
    x: np.ndarray,
    parameters: Optional[Any] = None,
) -> np.ndarray:
    """Build residual vector from constraints + driving dimensions."""
    ent_map = _entity_map(sketch)
    # Apply current x to a working copy of coordinates (we mutate a local dict)
    state: Dict[str, dict] = {eid: dict(ent) for eid, ent in ent_map.items()}

    for i, (kind, eid, attr) in enumerate(variables):
        if kind == "point":
            state[eid][attr] = float(x[i])
        elif kind == "radius":
            state[eid]["radius"] = float(x[i])
        elif kind == "angle":
            state[eid][attr] = float(x[i])

    residuals: List[float] = []

    # Constraints
    for con in sketch.constraints:
        ctype = con["type"]
        ents = con["entities"]
        params = con.get("parameters") or {}

        if ctype == "horizontal":
            _, _, _, dy = _line_vector(state, ents[0])
            residuals.append(dy)

        elif ctype == "vertical":
            _, _, dx, _ = _line_vector(state, ents[0])
            residuals.append(dx)

        elif ctype == "coincident":
            # point-point, point-arc-end, arc-end-arc-end
            a_id, b_id = ents[0], ents[1]
            a_ent = state.get(a_id, {})
            b_ent = state.get(b_id, {})
            endpoint = params.get("endpoint")  # "start" or "end" for arcs
            a_end = params.get("a_end")
            b_end = params.get("b_end")

            def _pos(ent: dict, end_spec: Optional[str]) -> Tuple[float, float]:
                if ent.get("type") == "point":
                    return float(ent["x"]), float(ent["y"])
                if ent.get("type") == "arc":
                    cx, cy = _get_point_coords(state, ent["center"])
                    r = float(ent["radius"])
                    ang = float(ent["start_angle"] if end_spec in (None, "start") else ent["end_angle"])
                    return _arc_endpoint(cx, cy, r, ang)
                # fallback
                return 0.0, 0.0

            ax, ay = _pos(a_ent, a_end or endpoint if a_ent.get("type") == "arc" else None)
            bx, by = _pos(b_ent, b_end or endpoint if b_ent.get("type") == "arc" else None)
            residuals.append(ax - bx)
            residuals.append(ay - by)

        elif ctype == "parallel":
            _, _, ax, ay = _line_vector(state, ents[0])
            _, _, bx, by = _line_vector(state, ents[1])
            # cross product ~ 0
            residuals.append(ax * by - ay * bx)

        elif ctype == "perpendicular":
            _, _, ax, ay = _line_vector(state, ents[0])
            _, _, bx, by = _line_vector(state, ents[1])
            residuals.append(ax * bx + ay * by)

        elif ctype == "equal":
            # length equality for lines
            _, _, ax, ay = _line_vector(state, ents[0])
            _, _, bx, by = _line_vector(state, ents[1])
            residuals.append(math.hypot(ax, ay) - math.hypot(bx, by))

        elif ctype == "tangent":
            # line-circle or circle-circle
            if state[ents[0]]["type"] == "line":
                line_id, circ_id = ents[0], ents[1]
            else:
                circ_id, line_id = ents[0], ents[1]
            sx, sy, dx, dy = _line_vector(state, line_id)
            # distance from circle center to infinite line == radius
            circ = state[circ_id]
            cx, cy = _get_point_coords(state, circ["center"])
            r = float(circ["radius"])
            # line: (dx, dy)
            length = math.hypot(dx, dy) or 1.0
            # signed distance
            dist = abs((cy - sy) * dx - (cx - sx) * dy) / length
            residuals.append(dist - r)

        elif ctype == "concentric":
            c1 = state[ents[0]]
            c2 = state[ents[1]]
            p1x, p1y = _get_point_coords(state, c1["center"])
            p2x, p2y = _get_point_coords(state, c2["center"])
            residuals.append(p1x - p2x)
            residuals.append(p1y - p2y)

        elif ctype == "equal_radius":
            # equal radius for circles or arcs
            e1 = state[ents[0]]
            e2 = state[ents[1]]
            if e1.get("type") in ("circle", "arc") and e2.get("type") in ("circle", "arc"):
                residuals.append(float(e1["radius"]) - float(e2["radius"]))
            else:
                residuals.append(0.0)  # no-op if not applicable

        elif ctype == "midpoint":
            # midpoint of line equals point
            line_id, pt_id = ents[0], ents[1]
            sx, sy, dx, dy = _line_vector(state, line_id)
            px, py = _get_point_coords(state, pt_id)
            residuals.append(sx + dx / 2 - px)
            residuals.append(sy + dy / 2 - py)

        elif ctype == "collinear":
            # point on line
            if len(ents) >= 2:
                sx, sy, dx, dy = _line_vector(state, ents[0])
                px, py = _get_point_coords(state, ents[1])
                residuals.append(dx * (py - sy) - dy * (px - sx))

        elif ctype == "symmetric":
            # two points symmetric across an axis line: midpoint on axis + connecting vector perpendicular to axis
            if len(ents) >= 3:
                pa, pb, axis = ents[0], ents[1], ents[2]
                ax, ay = _get_point_coords(state, pa)
                bx, by = _get_point_coords(state, pb)
                sx, sy, dx, dy = _line_vector(state, axis)
                mx, my = (ax + bx) * 0.5, (ay + by) * 0.5
                # midpoint lies on the infinite axis line
                residuals.append((mx - sx) * dy - (my - sy) * dx)
                # segment A-B is perpendicular to axis direction
                residuals.append((bx - ax) * dx + (by - ay) * dy)

        elif ctype == "equal_distance":
            # dist(A,B) == dist(C,D)
            if len(ents) >= 4:
                ax, ay = _get_point_coords(state, ents[0])
                bx, by = _get_point_coords(state, ents[1])
                cx, cy = _get_point_coords(state, ents[2])
                dx, dy = _get_point_coords(state, ents[3])
                d1 = math.hypot(bx - ax, by - ay)
                d2 = math.hypot(dx - cx, dy - cy)
                residuals.append(d1 - d2)

        elif ctype == "offset":
            # two lines parallel and separated by parameters["distance"] (signed optional via side)
            if len(ents) >= 2:
                _, _, ax, ay = _line_vector(state, ents[0])
                _, _, bx, by = _line_vector(state, ents[1])
                # parallel residual (cross product)
                residuals.append(ax * by - ay * bx)
                # distance residual
                sx, sy, dx, dy = _line_vector(state, ents[0])
                length = math.hypot(dx, dy) or 1.0
                # pick a point on second line (its start)
                p2x, p2y = _get_point_coords(state, state[ents[1]]["start_point"])
                dist = abs((p2y - sy) * dx - (p2x - sx) * dy) / length
                target = float(params.get("distance", 0.0))
                residuals.append(dist - abs(target))

        elif ctype == "fixed":
            # already handled by not including fixed points in variables
            pass

        # circle-circle tangent (external/internal)
        if ctype == "tangent" and state.get(ents[0], {}).get("type") in ("circle", "arc") and state.get(ents[1], {}).get("type") in ("circle", "arc"):
            c1 = state[ents[0]]
            c2 = state[ents[1]]
            p1x, p1y = _get_point_coords(state, c1["center"])
            p2x, p2y = _get_point_coords(state, c2["center"])
            r1 = float(c1["radius"])
            r2 = float(c2["radius"])
            dist = math.hypot(p2x - p1x, p2y - p1y)
            internal = bool(params.get("internal", False))
            target = abs(r1 - r2) if internal else (r1 + r2)
            residuals.append(dist - target)

    # Driving dimensions
    for dim in sketch.dimensions:
        if dim.get("driven", False):
            continue
        dtype = dim["type"]
        ents = dim["entities"]
        val = _resolve_value(dim["value"], parameters)

        if dtype == "length":
            _, _, dx, dy = _line_vector(state, ents[0])
            residuals.append(math.hypot(dx, dy) - val)

        elif dtype == "distance":
            # point-point distance
            ax, ay = _get_point_coords(state, ents[0])
            bx, by = _get_point_coords(state, ents[1])
            residuals.append(math.hypot(bx - ax, by - ay) - val)

        elif dtype == "radius":
            residuals.append(float(state[ents[0]]["radius"]) - val)

        elif dtype == "diameter":
            residuals.append(2.0 * float(state[ents[0]]["radius"]) - val)

        elif dtype == "angle":
            # angle between two lines
            _, _, a1x, a1y = _line_vector(state, ents[0])
            _, _, a2x, a2y = _line_vector(state, ents[1])
            ang1 = math.atan2(a1y, a1x)
            ang2 = math.atan2(a2y, a2x)
            diff = abs(ang1 - ang2)
            diff = min(diff, math.pi - diff)
            residuals.append(math.degrees(diff) - val)

        elif dtype == "ordinate":
            axis = (dim.get("parameters") or {}).get("axis", "x")
            px, py = _get_point_coords(state, ents[0])
            residuals.append((px if axis == "x" else py) - val)

        elif dtype == "sweep":  # optional arc sweep
            arc = state[ents[0]]
            sweep = float(arc["end_angle"]) - float(arc["start_angle"])
            residuals.append(sweep - val)

    return np.array(residuals, dtype=float)


def _numerical_jacobian(
    residual_fn,
    x: np.ndarray,
    eps: float = 1e-6,
) -> np.ndarray:
    n = len(x)
    r0 = residual_fn(x)
    m = len(r0)
    J = np.zeros((m, n))
    for j in range(n):
        xp = x.copy()
        xp[j] += eps
        rp = residual_fn(xp)
        J[:, j] = (rp - r0) / eps
    return J


def _rank_and_redundant(
    J: np.ndarray,
    residual_norms: Optional[np.ndarray] = None,
    tol: float = 1e-6,
) -> Tuple[int, List[int]]:
    """Return numerical rank and candidate redundant constraint indices.

    Uses greedy maximal independent-set selection on residual rows, preferring
    high residual-contribution residuals (QR / null-space style rank-revealing).
    Stable SVD rank is retained; low-contribution dependent residuals are reported
    as prune candidates.
    """
    if J.size == 0:
        return 0, []
    rank = int(np.linalg.matrix_rank(J, tol=tol))
    m, n = J.shape
    if rank == 0 or m == 0:
        return rank, list(range(m))

    if residual_norms is None:
        residual_norms = np.ones(m)
    residual_norms = np.asarray(residual_norms, dtype=float)

    # Prefer high residual-contribution rows for the independent set
    order = np.argsort(-residual_norms)

    selected: List[int] = []
    current_rank = 0
    for idx in order:
        trial = selected + [int(idx)]
        J_trial = J[trial]
        trial_rank = int(np.linalg.matrix_rank(J_trial, tol=tol))
        if trial_rank > current_rank:
            selected.append(int(idx))
            current_rank = trial_rank
            if current_rank >= rank:
                break

    selected_set = set(selected)
    redundant = [i for i in range(m) if i not in selected_set]
    return rank, redundant


def solve_sketch(
    sketch: Sketch,
    parameters: Optional[Any] = None,
    max_nfev: int = 50,
    tol: float = 1e-6,
    damp: float = 1e-4,
) -> Dict[str, Any]:
    """Solve the sketch constraints with Gauss-Newton.

    Returns dict with success, residual_norm, rank, dof, status, redundant (list of indices).
    Mutates the sketch entities in place on success (or best effort).
    """
    ent_map = _entity_map(sketch)
    variables, initial = _collect_variables(sketch, ent_map)
    if not variables:
        return {
            "success": True,
            "residual_norm": 0.0,
            "rank": 0,
            "dof": 0,
            "status": "fully",
            "redundant": [],
            "iterations": 0,
        }

    x0 = np.array([initial[f"{k}:{eid}:{a}"] for k, eid, a in variables], dtype=float)

    def residual_fn(x: np.ndarray) -> np.ndarray:
        return _compute_residuals(sketch, variables, x, parameters)

    x = x0.copy()
    best_x = x.copy()
    best_norm = np.inf
    for it in range(max_nfev):
        r = residual_fn(x)
        norm = float(np.linalg.norm(r))
        if norm < best_norm:
            best_norm = norm
            best_x = x.copy()
        if norm < tol:
            break
        J = _numerical_jacobian(residual_fn, x)
        # damped least squares
        A = J.T @ J + damp * np.eye(len(x))
        try:
            delta = np.linalg.solve(A, -J.T @ r)
        except np.linalg.LinAlgError:
            delta = -np.linalg.pinv(J) @ r
        x = x + delta
        # keep radii positive
        for i, (kind, _, _) in enumerate(variables):
            if kind == "radius" and x[i] < 1e-4:
                x[i] = 1e-4

    # Final residual + analysis
    final_r = residual_fn(best_x)
    final_norm = float(np.linalg.norm(final_r))
    J_final = _numerical_jacobian(residual_fn, best_x)
    rank, redundant_idxs = _rank_and_redundant(J_final, np.abs(final_r))
    n_vars = len(variables)
    dof = max(0, n_vars - rank)
    if final_norm < tol * 10:
        status = "fully" if dof == 0 else "under"
    elif rank < n_vars and final_norm > 1.0:
        status = "over"
    else:
        status = "failed" if final_norm > 1.0 else "under"

    success = final_norm < tol * 50 or status in ("fully", "under")

    # Write back best solution
    for i, (kind, eid, attr) in enumerate(variables):
        if kind == "point":
            ent = next(e for e in sketch.entities if e["id"] == eid)
            ent[attr] = float(best_x[i])
        elif kind == "radius":
            ent = next(e for e in sketch.entities if e["id"] == eid)
            ent["radius"] = float(best_x[i])
        elif kind == "angle":
            ent = next(e for e in sketch.entities if e["id"] == eid)
            ent[attr] = float(best_x[i])

    sketch.validate()

    return {
        "success": success,
        "residual_norm": final_norm,
        "rank": rank,
        "dof": dof,
        "status": status,
        "redundant": redundant_idxs,
        "iterations": it + 1,
        "variables": n_vars,
    }
