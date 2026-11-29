"""Lightweight 2D geometric constraint solver stub.

Uses scipy.optimize.least_squares to satisfy basic geometric constraints
and driving dimensions by adjusting free point coordinates, free radii,
and free arc start/end angles.
Fixed points and points locked by "fixed" constraints are held constant.

Supported constraints (matching sketch schema):
- horizontal, vertical, equal (lengths), coincident, parallel, perpendicular, fixed
- midpoint (point at midpoint of a line)
- collinear (two lines share the same infinite line)
- tangent (line–circle/arc or circle/arc–circle/arc; external by default, internal via parameters.internal=true for two circles)
- concentric (centers of two circles/arcs coincide)

Supported driving dimensions (numeric values or string parameter refs via ParameterStore):
- length (line), distance (two points), radius, diameter, angle (two lines, degrees)
- angle on a single arc entity: drives the sweep (end_angle - start_angle)

Returns residual reporting: per-constraint residual magnitudes for diagnostics.
Basic Jacobian-rank analysis for under/over/fully constrained detection
(numerical finite-difference Jacobian + matrix rank).
Not a full production solver (no sparsity, no conflict isolation yet).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple, Any

import numpy as np

try:
    from scipy.optimize import least_squares
except ImportError:  # pragma: no cover
    least_squares = None  # type: ignore


def _point_xy(ent: dict) -> Tuple[float, float]:
    return float(ent.get("x", 0.0)), float(ent.get("y", 0.0))


def _line_ends(sketch, line_id: str) -> Optional[Tuple[str, str]]:
    ent = sketch.get_entity(line_id)
    if not ent or ent.get("type") != "line":
        return None
    return ent.get("start_point"), ent.get("end_point")


def _circle_center_radius(sketch, eid: str, coords: Dict[str, Tuple[float, float]], radii: Dict[str, float]):
    """Return (cx, cy, r) for a circle or arc entity, or None if unavailable."""
    ent = sketch.get_entity(eid)
    if not ent or ent.get("type") not in ("circle", "arc"):
        return None
    center_id = ent.get("center")
    if center_id not in coords:
        return None
    cx, cy = coords[center_id]
    r = float(radii.get(eid, ent.get("radius", 0.0)))
    return cx, cy, r


def _resolve_dimension_value(val: Any, parameters: Optional[Any] = None) -> Optional[float]:
    """Resolve a dimension value to float.

    Numeric values are returned directly.
    String values are evaluated as parameter names or arithmetic expressions
    via ParameterStore.evaluate / evaluate_expression if provided.
    Returns None if unresolved (skipped).
    """
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return float(val)
    if isinstance(val, str) and parameters is not None:
        s = val.strip()
        if not s:
            return None
        try:
            # Prefer general expression evaluator if available
            if hasattr(parameters, "evaluate_expression"):
                return float(parameters.evaluate_expression(s))
            # Fall back to bare-name evaluate
            if hasattr(parameters, "evaluate"):
                return float(parameters.evaluate(s))
        except Exception:
            return None
    # Last attempt: pure numeric string
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _numerical_jacobian(residual_func, x: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Finite-difference Jacobian of residual_func at x.

    residual_func(x) -> 1D array of residuals.
    Returns J with shape (n_residuals, n_variables).
    """
    x = np.asarray(x, dtype=float)
    f0 = residual_func(x)
    f0 = np.atleast_1d(np.asarray(f0, dtype=float))
    n_res = f0.size
    n_vars = x.size
    J = np.zeros((n_res, n_vars), dtype=float)
    for j in range(n_vars):
        x_plus = x.copy()
        x_plus[j] += eps
        f_plus = np.atleast_1d(np.asarray(residual_func(x_plus), dtype=float))
        # Handle size mismatch (shouldn't happen for consistent residual)
        if f_plus.size != n_res:
            f_plus = np.resize(f_plus, n_res)
        J[:, j] = (f_plus - f0) / eps
    return J


def _analyze_jacobian_rank(residual_func, x: np.ndarray, tol: float = 1e-8) -> Dict[str, Any]:
    """Compute numerical Jacobian rank and derived DOF / constraint status.

    Returns dict with:
        jacobian_rank, n_vars, n_eq, dof_from_rank, redundant_count, constraint_status
    Status: "under" (dof > 0), "fully" (dof == 0 and no redundant), "over" (redundant > 0).
    """
    x = np.asarray(x, dtype=float)
    J = _numerical_jacobian(residual_func, x)
    n_vars = int(x.size)
    n_eq = int(J.shape[0])
    if n_eq == 0 or n_vars == 0:
        rank = 0
    else:
        rank = int(np.linalg.matrix_rank(J, tol=tol))
    dof = max(0, n_vars - rank)
    redundant = max(0, n_eq - rank)
    if redundant > 0:
        status = "over"
    elif dof > 0:
        status = "under"
    else:
        status = "fully"
    return {
        "jacobian_rank": rank,
        "n_vars": n_vars,
        "n_eq": n_eq,
        "dof_from_rank": dof,
        "redundant_count": redundant,
        "constraint_status": status,
    }


def _compute_residuals(sketch, coords: Dict[str, Tuple[float, float]], radii: Dict[str, float],
                       parameters: Optional[Any] = None,
                       angles: Optional[Dict[str, Tuple[float, float]]] = None) -> Tuple[List[float], List[dict]]:
    """Compute residual vector and per-constraint residual reports.

    angles: optional mapping arc_id -> (start_angle, end_angle) in degrees.
    """
    res: List[float] = []
    reports: List[dict] = []
    angles = angles or {}

    # Geometric constraints
    for con in sketch.constraints:
        ctype = con.get("type")
        ents = con.get("entities", [])
        cid = con.get("id", ctype)
        local_res: List[float] = []

        if ctype == "horizontal" and len(ents) >= 1:
            ends = _line_ends(sketch, ents[0])
            if ends and ends[0] in coords and ends[1] in coords:
                _, y1 = coords[ends[0]]
                _, y2 = coords[ends[1]]
                local_res.append(y2 - y1)

        elif ctype == "vertical" and len(ents) >= 1:
            ends = _line_ends(sketch, ents[0])
            if ends and ends[0] in coords and ends[1] in coords:
                x1, _ = coords[ends[0]]
                x2, _ = coords[ends[1]]
                local_res.append(x2 - x1)

        elif ctype == "coincident" and len(ents) >= 2:
            a, b = ents[0], ents[1]
            if a in coords and b in coords:
                ax, ay = coords[a]
                bx, by = coords[b]
                local_res.append(bx - ax)
                local_res.append(by - ay)

        elif ctype == "equal" and len(ents) >= 2:
            e1, e2 = ents[0], ents[1]
            ends1 = _line_ends(sketch, e1)
            ends2 = _line_ends(sketch, e2)
            if ends1 and ends2 and all(p in coords for p in ends1 + ends2):
                def length(ends):
                    x1, y1 = coords[ends[0]]
                    x2, y2 = coords[ends[1]]
                    return np.hypot(x2 - x1, y2 - y1)
                local_res.append(length(ends1) - length(ends2))

        elif ctype in ("parallel", "perpendicular") and len(ents) >= 2:
            ends1 = _line_ends(sketch, ents[0])
            ends2 = _line_ends(sketch, ents[1])
            if ends1 and ends2 and all(p in coords for p in ends1 + ends2):
                x1a, y1a = coords[ends1[0]]
                x1b, y1b = coords[ends1[1]]
                x2a, y2a = coords[ends2[0]]
                x2b, y2b = coords[ends2[1]]
                dx1, dy1 = x1b - x1a, y1b - y1a
                dx2, dy2 = x2b - x2a, y2b - y2a
                if ctype == "parallel":
                    local_res.append(dx1 * dy2 - dy1 * dx2)
                else:
                    local_res.append(dx1 * dx2 + dy1 * dy2)

        elif ctype == "midpoint" and len(ents) >= 2:
            point_id = None
            line_id = None
            for e in ents[:2]:
                ent = sketch.get_entity(e)
                if ent and ent.get("type") == "point":
                    point_id = e
                elif ent and ent.get("type") == "line":
                    line_id = e
            if point_id and line_id and point_id in coords:
                ends = _line_ends(sketch, line_id)
                if ends and ends[0] in coords and ends[1] in coords:
                    mx = (coords[ends[0]][0] + coords[ends[1]][0]) / 2.0
                    my = (coords[ends[0]][1] + coords[ends[1]][1]) / 2.0
                    px, py = coords[point_id]
                    local_res.append(px - mx)
                    local_res.append(py - my)

        elif ctype == "collinear" and len(ents) >= 2:
            ends1 = _line_ends(sketch, ents[0])
            ends2 = _line_ends(sketch, ents[1])
            if ends1 and ends2 and all(p in coords for p in ends1 + ends2):
                x1a, y1a = coords[ends1[0]]
                x1b, y1b = coords[ends1[1]]
                x2a, y2a = coords[ends2[0]]
                x2b, y2b = coords[ends2[1]]
                dx1, dy1 = x1b - x1a, y1b - y1a
                dx2, dy2 = x2b - x2a, y2b - y2a
                # connecting vector from first start to second start
                dxc, dyc = x2a - x1a, y2a - y1a
                # collinear: second start lies on infinite line of first
                local_res.append(dx1 * dyc - dy1 * dxc)
                # and directions parallel (so whole second segment is on the line)
                local_res.append(dx1 * dy2 - dy1 * dx2)

        elif ctype == "tangent" and len(ents) >= 2:
            a, b = ents[0], ents[1]
            ent_a = sketch.get_entity(a)
            ent_b = sketch.get_entity(b)
            type_a = ent_a.get("type") if ent_a else None
            type_b = ent_b.get("type") if ent_b else None

            # Normalize so line is first when mixed
            if type_a in ("circle", "arc") and type_b == "line":
                a, b = b, a
                type_a, type_b = type_b, type_a

            if type_a == "line" and type_b in ("circle", "arc"):
                ends = _line_ends(sketch, a)
                circ = _circle_center_radius(sketch, b, coords, radii)
                if ends and circ and ends[0] in coords and ends[1] in coords:
                    x1, y1 = coords[ends[0]]
                    x2, y2 = coords[ends[1]]
                    cx, cy, r = circ
                    dx, dy = x2 - x1, y2 - y1
                    length = np.hypot(dx, dy)
                    if length > 1e-12:
                        # signed distance from center to infinite line
                        dist = abs(dx * (y1 - cy) - dy * (x1 - cx)) / length
                        local_res.append(dist - r)

            elif type_a in ("circle", "arc") and type_b in ("circle", "arc"):
                c1 = _circle_center_radius(sketch, a, coords, radii)
                c2 = _circle_center_radius(sketch, b, coords, radii)
                if c1 and c2:
                    cx1, cy1, r1 = c1
                    cx2, cy2, r2 = c2
                    d = np.hypot(cx2 - cx1, cy2 - cy1)
                    # Internal if constraint parameters request it; otherwise external (CAD default)
                    params = con.get("parameters") or {}
                    if params.get("internal"):
                        # Internal tangent: centers distance equals |r1 - r2|
                        local_res.append(d - abs(r1 - r2))
                    else:
                        # External tangent residual (most common CAD default)
                        local_res.append(d - (r1 + r2))

        elif ctype == "concentric" and len(ents) >= 2:
            c1 = _circle_center_radius(sketch, ents[0], coords, radii)
            c2 = _circle_center_radius(sketch, ents[1], coords, radii)
            if c1 and c2:
                cx1, cy1, _ = c1
                cx2, cy2, _ = c2
                local_res.append(cx2 - cx1)
                local_res.append(cy2 - cy1)

        if local_res:
            res.extend(local_res)
            reports.append({
                "id": cid,
                "type": ctype,
                "residual_norm": float(np.linalg.norm(local_res)),
                "n_residuals": len(local_res),
            })

    # Driving dimensions
    for dim in getattr(sketch, "dimensions", []) or []:
        if dim.get("driven", False):
            continue
        val = _resolve_dimension_value(dim.get("value"), parameters)
        if val is None:
            continue
        dtype = dim.get("type")
        ents = dim.get("entities", [])
        did = dim.get("id", dtype)
        local_res: List[float] = []

        if dtype == "length" and len(ents) >= 1:
            ends = _line_ends(sketch, ents[0])
            if ends and ends[0] in coords and ends[1] in coords:
                x1, y1 = coords[ends[0]]
                x2, y2 = coords[ends[1]]
                length = np.hypot(x2 - x1, y2 - y1)
                local_res.append(length - val)

        elif dtype == "distance" and len(ents) >= 2:
            a, b = ents[0], ents[1]
            if a in coords and b in coords:
                ax, ay = coords[a]
                bx, by = coords[b]
                dist = np.hypot(bx - ax, by - ay)
                local_res.append(dist - val)

        elif dtype in ("radius", "diameter") and len(ents) >= 1:
            eid = ents[0]
            if eid in radii:
                r = radii[eid]
                target = val if dtype == "radius" else val / 2.0
                local_res.append(r - target)

        elif dtype == "angle" and len(ents) >= 2:
            ends1 = _line_ends(sketch, ents[0])
            ends2 = _line_ends(sketch, ents[1])
            if ends1 and ends2 and all(p in coords for p in ends1 + ends2):
                x1a, y1a = coords[ends1[0]]
                x1b, y1b = coords[ends1[1]]
                x2a, y2a = coords[ends2[0]]
                x2b, y2b = coords[ends2[1]]
                ang1 = np.degrees(np.arctan2(y1b - y1a, x1b - x1a))
                ang2 = np.degrees(np.arctan2(y2b - y2a, x2b - x2a))
                delta = (ang2 - ang1) % 360.0
                diff = min(delta, 360.0 - delta) - abs(val)
                local_res.append(diff)

        elif dtype == "angle" and len(ents) == 1:
            # Driving sweep angle of a single arc (end_angle - start_angle)
            eid = ents[0]
            ent = sketch.get_entity(eid)
            if ent and ent.get("type") == "arc":
                if eid in angles:
                    sa, ea = angles[eid]
                else:
                    sa = float(ent.get("start_angle", 0.0))
                    ea = float(ent.get("end_angle", 90.0))
                sweep = (ea - sa) % 360.0
                # Residual drives the absolute sweep toward the absolute target value
                local_res.append(sweep - abs(val))

        if local_res:
            res.extend(local_res)
            reports.append({
                "id": did,
                "type": f"dimension:{dtype}",
                "residual_norm": float(np.linalg.norm(local_res)),
                "n_residuals": len(local_res),
            })

    return res, reports


def solve_sketch(
    sketch,
    max_nfev: int = 200,
    tol: float = 1e-8,
    parameters: Optional[Any] = None,
) -> Dict[str, object]:
    """Solve basic geometric constraints and driving dimensions on a Sketch in-place.

    Optional `parameters` (ParameterStore) is used to resolve string dimension values
    (parameter names or arithmetic expressions such as "width * 2 + offset") to numeric targets.

    Returns a result dict:
        {
            "success": bool,
            "cost": float,
            "nfev": int,
            "message": str,
            "residuals": List[dict],  # per-constraint residual norms
            "dof_estimate": int,      # free vars - residual count (rough, not Jacobian rank)
            "jacobian_rank": int,
            "dof_from_rank": int,     # n_vars - rank (more accurate)
            "redundant_count": int,
            "constraint_status": str, # "under" | "fully" | "over"
        }
    """
    if least_squares is None:
        return {"success": False, "cost": float("inf"), "nfev": 0, "message": "scipy not available",
                "residuals": [], "dof_estimate": 0,
                "jacobian_rank": 0, "dof_from_rank": 0, "redundant_count": 0, "constraint_status": "unknown"}

    # Collect free points (not fixed flag and not subject of a fixed constraint)
    locked: Set[str] = set()
    for ent in sketch.entities:
        if ent.get("type") == "point" and ent.get("fixed", False):
            locked.add(ent["id"])
    for con in sketch.constraints:
        if con.get("type") == "fixed":
            for eid in con.get("entities", []):
                e = sketch.get_entity(eid)
                if e and e.get("type") == "point":
                    locked.add(eid)

    free_points: List[str] = []
    for ent in sketch.entities:
        if ent.get("type") == "point" and ent["id"] not in locked:
            free_points.append(ent["id"])

    free_radii: List[str] = []
    for ent in sketch.entities:
        if ent.get("type") in ("circle", "arc"):
            free_radii.append(ent["id"])

    free_arc_angles: List[Tuple[str, str]] = []  # (arc_id, "start"|"end")
    for ent in sketch.entities:
        if ent.get("type") == "arc":
            free_arc_angles.append((ent["id"], "start"))
            free_arc_angles.append((ent["id"], "end"))

    if not free_points and not free_radii and not free_arc_angles:
        return {"success": True, "cost": 0.0, "nfev": 0, "message": "no free variables",
                "residuals": [], "dof_estimate": 0,
                "jacobian_rank": 0, "dof_from_rank": 0, "redundant_count": 0, "constraint_status": "fully"}

    # Index map
    idx: Dict[str, Tuple[int, int]] = {}
    radius_idx: Dict[str, int] = {}
    angle_idx: Dict[Tuple[str, str], int] = {}  # (arc_id, which) -> index in x
    x0_list: List[float] = []
    offset = 0
    for pid in free_points:
        ent = sketch.get_entity(pid)
        x, y = _point_xy(ent)
        idx[pid] = (offset, offset + 1)
        x0_list.extend([x, y])
        offset += 2
    for rid in free_radii:
        ent = sketch.get_entity(rid)
        r = float(ent.get("radius", 1.0))
        radius_idx[rid] = offset
        x0_list.append(max(r, 1e-6))
        offset += 1
    for aid, which in free_arc_angles:
        ent = sketch.get_entity(aid)
        ang = float(ent.get("start_angle" if which == "start" else "end_angle", 0.0))
        angle_idx[(aid, which)] = offset
        x0_list.append(ang)
        offset += 1
    x0 = np.asarray(x0_list, dtype=float)

    def residual(x: np.ndarray) -> np.ndarray:
        coords: Dict[str, Tuple[float, float]] = {}
        for pid, (ix, iy) in idx.items():
            coords[pid] = (float(x[ix]), float(x[iy]))
        for ent in sketch.entities:
            if ent.get("type") == "point" and ent["id"] not in idx:
                coords[ent["id"]] = _point_xy(ent)

        radii: Dict[str, float] = {}
        for rid, ir in radius_idx.items():
            radii[rid] = float(x[ir])
        for ent in sketch.entities:
            if ent.get("type") in ("circle", "arc") and ent["id"] not in radii:
                radii[ent["id"]] = float(ent.get("radius", 1.0))

        angles: Dict[str, Tuple[float, float]] = {}
        # Pre-populate from current entities
        for ent in sketch.entities:
            if ent.get("type") == "arc":
                angles[ent["id"]] = (
                    float(ent.get("start_angle", 0.0)),
                    float(ent.get("end_angle", 90.0)),
                )
        # Override with free variables
        for (aid, which), ia in angle_idx.items():
            sa, ea = angles.get(aid, (0.0, 90.0))
            if which == "start":
                sa = float(x[ia])
            else:
                ea = float(x[ia])
            angles[aid] = (sa, ea)

        res_list, _ = _compute_residuals(sketch, coords, radii, parameters, angles)
        return np.asarray(res_list, dtype=float) if res_list else np.array([], dtype=float)

    init_res = residual(x0)
    if init_res.size == 0 or np.allclose(init_res, 0.0, atol=tol):
        # Build report from initial (satisfied)
        coords = {}
        for pid, (ix, iy) in idx.items():
            coords[pid] = (float(x0[ix]), float(x0[iy]))
        for ent in sketch.entities:
            if ent.get("type") == "point" and ent["id"] not in idx:
                coords[ent["id"]] = _point_xy(ent)
        radii = {rid: float(x0[ir]) for rid, ir in radius_idx.items()}
        for ent in sketch.entities:
            if ent.get("type") in ("circle", "arc") and ent["id"] not in radii:
                radii[ent["id"]] = float(ent.get("radius", 1.0))
        angles = {}
        for ent in sketch.entities:
            if ent.get("type") == "arc":
                angles[ent["id"]] = (
                    float(ent.get("start_angle", 0.0)),
                    float(ent.get("end_angle", 90.0)),
                )
        for (aid, which), ia in angle_idx.items():
            sa, ea = angles.get(aid, (0.0, 90.0))
            if which == "start":
                sa = float(x0[ia])
            else:
                ea = float(x0[ia])
            angles[aid] = (sa, ea)
        _, reports = _compute_residuals(sketch, coords, radii, parameters, angles)
        analysis = _analyze_jacobian_rank(residual, x0)
        return {"success": True, "cost": 0.0, "nfev": 0, "message": "already satisfied",
                "residuals": reports, "dof_estimate": len(x0) - init_res.size,
                **analysis}

    lower = np.full_like(x0, -np.inf)
    for ir in radius_idx.values():
        lower[ir] = 0.0
    result = least_squares(residual, x0, bounds=(lower, np.inf), ftol=tol, xtol=tol, gtol=tol, max_nfev=max_nfev)

    # Write back
    for pid, (ix, iy) in idx.items():
        ent = sketch.get_entity(pid)
        if ent is not None:
            ent["x"] = float(result.x[ix])
            ent["y"] = float(result.x[iy])
    for rid, ir in radius_idx.items():
        ent = sketch.get_entity(rid)
        if ent is not None:
            ent["radius"] = float(max(result.x[ir], 0.0))
    for (aid, which), ia in angle_idx.items():
        ent = sketch.get_entity(aid)
        if ent is not None:
            key = "start_angle" if which == "start" else "end_angle"
            ent[key] = float(result.x[ia])

    sketch.validate()

    # Final residual report
    final_x = result.x
    coords = {}
    for pid, (ix, iy) in idx.items():
        coords[pid] = (float(final_x[ix]), float(final_x[iy]))
    for ent in sketch.entities:
        if ent.get("type") == "point" and ent["id"] not in idx:
            coords[ent["id"]] = _point_xy(ent)
    radii = {rid: float(final_x[ir]) for rid, ir in radius_idx.items()}
    for ent in sketch.entities:
        if ent.get("type") in ("circle", "arc") and ent["id"] not in radii:
            radii[ent["id"]] = float(ent.get("radius", 1.0))
    angles = {}
    for ent in sketch.entities:
        if ent.get("type") == "arc":
            angles[ent["id"]] = (
                float(ent.get("start_angle", 0.0)),
                float(ent.get("end_angle", 90.0)),
            )
    for (aid, which), ia in angle_idx.items():
        sa, ea = angles.get(aid, (0.0, 90.0))
        if which == "start":
            sa = float(final_x[ia])
        else:
            ea = float(final_x[ia])
        angles[aid] = (sa, ea)
    _, reports = _compute_residuals(sketch, coords, radii, parameters, angles)
    n_vars = len(x0)
    final_res = residual(final_x)
    n_eq = int(final_res.size)
    analysis = _analyze_jacobian_rank(residual, final_x)

    return {
        "success": bool(result.success),
        "cost": float(result.cost),
        "nfev": int(result.nfev),
        "message": str(result.message),
        "residuals": reports,
        "dof_estimate": max(0, n_vars - n_eq),
        **analysis,
    }

