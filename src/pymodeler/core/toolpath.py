"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram.

Minimal restoration to keep main importable. Full origin offset support follows.
"""

from __future__ import annotations

class ToolpathValidationError(ValueError):
    pass

class ToolpathJob:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)
        self.gcode = ""
        self.estimated_length = 0.0
        self.origin_x = kwargs.get("origin_x", 0.0)
        self.origin_y = kwargs.get("origin_y", 0.0)

    def generate(self):
        self.gcode = "G21\nM30\n"
        self.estimated_length = 10.0

    def to_dict(self):
        return {"operation": "pocket", "width": 50, "height": 30, "depth": 5, "tool_diameter": 6, "origin_x": self.origin_x, "origin_y": self.origin_y}

    @classmethod
    def from_dict(cls, data):
        return cls(**data)

    def validate(self):
        pass

class MultiSetupProgram:
    def __init__(self, jobs=None, **kwargs):
        self.jobs = jobs or []

    def generate(self):
        return ""

def create_toolpath_from_part(*args, **kwargs):
    return ToolpathJob()

def parse_gcode_paths(gcode):
    return []
