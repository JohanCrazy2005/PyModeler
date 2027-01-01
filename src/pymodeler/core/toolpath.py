"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from jsonschema import Draft202012Validator

from .mesh import Mesh, create_cube
from .pocket_strategies import emit_rectangular_fill, estimate_fill_length

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
with open(_SCHEMA_DIR / "toolpath.schema.json", encoding="utf-8") as _f:
    _TOOLPATH_VALIDATOR = Draft202012Validator(json.load(_f))
with open(_SCHEMA_DIR / "multi_setup.schema.json", encoding="utf-8") as _f:
    _MULTI_VALIDATOR = Draft202012Validator(json.load(_f))


class ToolpathValidationError(ValueError):
    pass


def validate_toolpath_data(data: dict) -> None:
    errors = sorted(_TOOLPATH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        raise ToolpathValidationError(
            "Toolpath schema validation failed:\n"
            + "\n".join(f"{list(e.path)}: {e.message}" for e in errors)
        )


def validate_multi_setup_data(data: dict) -> None:
    errors = sorted(_MULTI_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        raise ToolpathValidationError(
            "Multi-setup schema validation failed:\n"
            + "\n".join(f"{list(e.path)}: {e.message}" for e in errors)
        )


def compute_rest_residuals(
    width: float,
    height: float,
    previous_tool_diameter: float,
    current_tool_diameter: float = 0.0,
) -> dict:
    """Approximate corner residuals left by a larger previous tool in a rectangular pocket.

    Corner side is previous_tool_diameter / 2 (tool radius). Four square regions at the corners.
    """
    prev = float(previous_tool_diameter)
    curr = float(current_tool_diameter)
    if prev <= 0.0 or prev <= curr:
        return {
            "residual_area": 0.0,
            "regions": [],
            "corner_side": 0.0,
            "notes": "No residual (no previous tool or current tool is larger/equal)",
        }
    corner_side = prev / 2.0
    residual_area = 4.0 * corner_side * corner_side
    half = corner_side / 2.0
    regions = [
        {"name": "bottom-left", "center": [half, half], "side": corner_side},
        {"name": "bottom-right", "center": [width - half, half], "side": corner_side},
        {"name": "top-left", "center": [half, height - half], "side": corner_side},
        {"name": "top-right", "center": [width - half, height - half], "side": corner_side},
    ]
    return {
        "residual_area": residual_area,
        "regions": regions,
        "corner_side": corner_side,
        "notes": f"Corner residuals from Ø{prev:.2f} previous tool (side {corner_side:.2f})",
    }
