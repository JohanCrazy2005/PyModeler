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
- length (line), distance (two points), radius, diameter,
  angle (two lines in degrees, or single arc sweep = end_angle - start_angle)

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
