_PART = '"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Generates simple 2.5D pocket/contour G-code with origin offsets, coolant, helical entry stubs, etc.
Includes stock-driven factories, facing overshoot, adaptive stepover estimates, and rest-machining residuals.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import jsonschema
from jsonschema import Draft202012Validator

from .mesh import Mesh

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_TOOLPATH_SCHEMA_PATH = _SCHEMA_DIR / "toolpath.schema.json"
_MULTI_SCHEMA_PATH = _SCHEMA_DIR / "multi_setup.schema.json"

with open(_TOOLPATH_SCHEMA_PATH, encoding="utf-8") as f:
    TOOLPATH_SCHEMA = json.load(f)
with open(_MULTI_SCHEMA_PATH, encoding="utf-8") as f:
    MULTI_SETUP_SCHEMA = json.load(f)

_TOOLPATH_VALIDATOR = Draft202012Validator(TOOLPATH_SCHEMA)
_MULTI_VALIDATOR = Draft202012Validator(MULTI_SETUP_SCHEMA)


class ToolpathValidationError(ValueError):
    """Raised when toolpath data fails schema validation."""


def validate_toolpath_data(data: dict) -> None:
    """Validate a dict against the ToolpathJob JSON Schema."""
    errors = sorted(_TOOLPATH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise ToolpathValidationError("Toolpath schema validation failed:\n" + "\n".join(messages))


def validate_multi_setup_data(data: dict) -> None:
    """Validate a dict against the MultiSetupProgram JSON Schema."""
    errors = sorted(_MULTI_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise ToolpathValidationError("Multi-setup schema validation failed:\n" + "\n".join(messages))


class ToolpathJob:
    """Schema-validated simple 2.5D toolpath job that emits G-code."""

    def __init__(
        self,
        operation: str = "pocket",
        width: float = 50.0,
        height: float = 30.0,
        depth: float = 5.0,
        tool_diameter: float = 6.0,
        strategy: str = "concentric",
        stepover_fraction: float = 0.5,
        depth_of_cut: float = 1.0,
        feed: float = 500.0,
        plunge_feed: float = 150.0,
        safe_z: float = 5.0,
        spindle_speed: int = 12000,
        origin_x: float = 0.0,
        origin_y: float = 0.0,
        unit: str = "mm",
        name: str = "Toolpath",
        id: Optional[str] = None,
        lead_in_length: float = 0.0,
        lead_out_length: float = 0.0,
        corner_radius: float = 0.0,
        adaptive_stepover: bool = False,
        adaptive_outer_factor: float = 0.45,
        compensation: str = "none",
        tool_number: int = 1,
        coolant: str = "none",
        coolant_dwell: float = 0.0,
        rest_machining: bool = False,
        previous_tool_diameter: float = 0.0,'
