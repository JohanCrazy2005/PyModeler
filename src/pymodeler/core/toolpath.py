"""Toolpath / G-code generation (stub placeholder restored for importability)."""
from __future__ import annotations
from typing import Any, Optional

class ToolpathJob:
    def __init__(self, *args, **kwargs):
        self.id = kwargs.get("id", "tp_stub")
        self.gcode = ""

    def to_dict(self):
        return {"id": self.id}

    def generate_gcode(self, *args, **kwargs):
        return "(stub gcode)"

def generate_sketch_profile_gcode(*args, **kwargs):
    return "(stub profile gcode)"

class ToolpathValidationError(ValueError):
    pass

def validate_toolpath_data(data):
    pass
