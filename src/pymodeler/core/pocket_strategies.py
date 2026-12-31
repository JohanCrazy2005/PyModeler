"""Rectangular pocket fill strategies for ToolpathJob."""
from __future__ import annotations

from typing import List


def emit_rectangular_fill(
    lines: List[str],
    *,
    origin_x: float,
    origin_y: float,
    width: float,
    height: float,
    tool_r: float,
    feed: float,
    stepover_fraction: float,
    tool_diameter: float,
    strategy: str = "concentric",
) -> None:
    """Append G01 moves for concentric (single loop) or zigzag raster fill."""
    x0 = origin_x + tool_r
    y0 = origin_y + tool_r
    x1 = origin_x + width - tool_r
    y1 = origin_y + height - tool_r
    if x1 <= x0 or y1 <= y0:
        lines.append("(region too small for tool)")
        return

    strat = (strategy or "concentric").lower()
    if strat in ("zigzag", "raster"):
        step = max(0.1, tool_diameter * max(0.05, min(0.95, stepover_fraction)))
        lines.append(f"(Zigzag pocket stepover={step:.3f})")
        y = y0
        direction = 1
        first_pass = True
        while y <= y1 + 1e-9:
            xb = x1 if direction > 0 else x0
            if not first_pass:
                lines.append(f"G01 Y{y:.3f} F{feed}")
            else:
                first_pass = False
            lines.append(f"G01 X{xb:.3f} F{feed}")
            y += step
            direction *= -1
        if abs((y - step) - y1) > 1e-6 and (y - step) < y1:
            lines.append(f"G01 Y{y1:.3f} F{feed}")
            lines.append(f"G01 X{x0 if direction > 0 else x1:.3f} F{feed}")
        return

    # Default: single concentric inset contour loop
    lines.append(f"G01 X{x1:.3f} F{feed}")
    lines.append(f"G01 Y{y1:.3f}")
    lines.append(f"G01 X{x0:.3f}")
    lines.append(f"G01 Y{y0:.3f}")


def estimate_fill_length(
    width: float,
    height: float,
    depth: float,
    tool_diameter: float,
    stepover_fraction: float,
    strategy: str = "concentric",
) -> float:
    """Rough path-length estimate for rectangular fill."""
    strat = (strategy or "concentric").lower()
    if strat in ("zigzag", "raster"):
        step = max(0.1, tool_diameter * max(0.05, min(0.95, stepover_fraction)))
        usable_h = max(0.0, height - tool_diameter)
        n_passes = max(1, int(usable_h / step) + 1)
        return n_passes * max(0.0, width - tool_diameter) + usable_h
    return max(10.0, width + height + depth * 2)
