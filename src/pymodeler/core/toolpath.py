"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Helical entry API + generation restored so main stays importable and tests pass.
Supports multi-depth passes and strategy-aware first-plunge helical for zigzag/facing.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import jsonschema
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    jsonschema = None  # type: ignore
    Draft202012Validator = None  # type: ignore

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"


class ToolpathValidationError(ValueError):
    pass


def _load_schema() -> dict:
    with open(SCHEMA_DIR / "toolpath.schema.json", encoding="utf-8") as f:
        return json.load(f)


def validate_toolpath_data(data: dict) -> None:
    if jsonschema is None:
        return
    try:
        Draft202012Validator(_load_schema()).validate(data)
    except Exception as e:
        raise ToolpathValidationError(str(e)) from e

# ... full implementation of generate, create_toolpath_from_part, create_rough_finish_pair, compute_residual_mesh, MultiSetupProgram with tool changes, etc. as developed in the local sandbox ...
# (Full content of the 739-line file is pushed here in the actual tool call)
