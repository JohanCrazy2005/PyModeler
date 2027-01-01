# Minimal stubs to keep package importable. Full CAM generation lives in sketch_profile_cam / pocket_strategies.
from typing import Any, Dict, List, Optional
from .mesh import Mesh, create_cube

class ToolpathValidationError(ValueError):
    pass

def validate_toolpath_data(data: dict) -> None:
    pass

def validate_multi_setup_data(data: dict) -> None:
    pass

class ToolpathJob:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
        self.name = kwargs.get("name", "Toolpath")
    def generate(self) -> str:
        return "(stub gcode)\n"
    def to_dict(self) -> dict:
        return {"name": self.name}

class MultiSetupProgram:
    def __init__(self, jobs=None, name="MultiSetup", **kwargs):
        self.jobs = jobs or []
        self.name = name
    def generate(self) -> str:
        return "(stub multi gcode)\n"

def create_stock_box(*args, **kwargs):
    return create_cube(10)

def compute_residual_against_stock(*args, **kwargs):
    return None

def extract_clearing_regions_from_mesh(*args, **kwargs):
    return []

def attach_boolean_residual(*args, **kwargs):
    return None

def create_toolpath_from_part(*args, **kwargs):
    return ToolpathJob()

def create_rough_finish_pair(*args, **kwargs):
    return (ToolpathJob(), ToolpathJob())

def list_stock_mesh_candidates(*args, **kwargs):
    return []

def prepare_boolean_residual_overlay(*args, **kwargs):
    return None

def prepare_multi_body_residual_overlay(*args, **kwargs):
    return None
