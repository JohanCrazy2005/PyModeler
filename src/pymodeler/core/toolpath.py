"""Minimal toolpath stubs so the package remains importable.

Full implementation is tracked in docs/NEXT_STEPS.md.
"""

class ToolpathValidationError(ValueError):
    pass

def validate_toolpath_data(data):
    pass

def validate_multi_setup_data(data):
    pass

class ToolpathJob:
    def __init__(self, data=None):
        self.data = data or {}

class MultiSetupProgram:
    def __init__(self, data=None):
        self.data = data or {}

def create_toolpath_from_part(*args, **kwargs):
    return ToolpathJob()

__all__ = [
    "MultiSetupProgram",
    "validate_multi_setup_data",
    "ToolpathJob",
    "ToolpathValidationError",
    "validate_toolpath_data",
    "create_toolpath_from_part",
]
