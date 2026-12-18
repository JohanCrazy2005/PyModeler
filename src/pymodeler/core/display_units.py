"""Display unit helpers for UI.

Base length unit is millimeters. Display preference (mm or in) is stored in QSettings.
"""

from __future__ import annotations

from PyQt6.QtCore import QSettings

MM_PER_IN = 25.4


def get_display_unit() -> str:
    """Return the persisted display unit preference ('mm' or 'in')."""
    settings = QSettings("PyModeler", "PyModeler")
    unit = settings.value("display_unit", "mm")
    return unit if unit in ("mm", "in") else "mm"


def set_display_unit(unit: str) -> str:
    """Persist a display unit preference ('mm' or 'in').

    Invalid values are coerced to 'mm'. Returns the unit that was stored.
    """
    normalized = unit if unit in ("mm", "in") else "mm"
    settings = QSettings("PyModeler", "PyModeler")
    settings.setValue("display_unit", normalized)
    return normalized


def to_display(mm_value: float, unit: str | None = None) -> float:
    """Convert a base (mm) value to the current display unit."""
    u = unit or get_display_unit()
    if u == "in":
        return mm_value / MM_PER_IN
    return mm_value


def from_display(display_value: float, unit: str | None = None) -> float:
    """Convert a display-unit value back to base millimeters."""
    u = unit or get_display_unit()
    if u == "in":
        return display_value * MM_PER_IN
    return display_value


def unit_suffix(unit: str | None = None) -> str:
    """Return the appropriate suffix string for spinboxes / labels."""
    u = unit or get_display_unit()
    return " in" if u == "in" else " mm"
