"""Viewport material assignment UI helpers (headless-safe core)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple


MATERIAL_PRESETS: Dict[str, Tuple[Tuple[float, float, float], float]] = {
    "Gray": ((0.7, 0.7, 0.75), 1.0),
    "Steel": ((0.55, 0.6, 0.65), 1.0),
    "Wood": ((0.83, 0.72, 0.59), 1.0),
    "Accent Blue": ((0.2, 0.45, 0.85), 1.0),
    "Residual Red": ((1.0, 0.2, 0.2), 0.35),
}


def apply_preset_material(
    viewport: Any,
    object_name: str,
    preset_name: str,
) -> Optional[Dict[str, Any]]:
    """Assign a named preset material to a scene object on the viewport.

    Returns the material dict after assignment, or None if preset unknown
    or viewport lacks set_object_material.
    """
    if preset_name not in MATERIAL_PRESETS:
        return None
    if not hasattr(viewport, "set_object_material"):
        return None
    color, alpha = MATERIAL_PRESETS[preset_name]
    viewport.set_object_material(object_name, color=color, alpha=alpha, name=preset_name)
    if hasattr(viewport, "get_object_material"):
        return viewport.get_object_material(object_name)
    return {"name": preset_name, "color": color, "alpha": alpha}


def list_material_presets() -> List[str]:
    """Return ordered preset names for UI comboboxes / dialogs."""
    return list(MATERIAL_PRESETS.keys())
