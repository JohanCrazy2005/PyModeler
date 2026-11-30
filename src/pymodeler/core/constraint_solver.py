"""Lightweight geometric constraint solver for PyModeler sketches.

Uses a Gauss-Newton style iteration with numerical Jacobian (numpy only).
Supports horizontal, vertical, coincident (incl. arc endpoints), parallel,
perpendicular, equal, tangent (line-circle, circle-circle external/internal),
concentric, midpoint, collinear, fixed, plus driving dimensions.
Reports residual norms, Jacobian rank, DOF status, and candidate redundant
constraints via sequential rank pruning.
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
            # radius free unless a fixed-radius dimension or we treat all free by default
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
