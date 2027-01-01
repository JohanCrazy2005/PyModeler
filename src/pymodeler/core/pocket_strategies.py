"""Rectangular pocket fill strategies for ToolpathJob."""
from __future__ import annotations

import math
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
    adaptive_stepover: bool = False,
    adaptive_outer_factor: float = 0.45,
) -> None:
    """Append G01 moves for concentric, zigzag, spiral, archimedean, morph, or facing rectangular fills.
    When adaptive_stepover is True, outer passes use a smaller stepover (denser near boundaries).
    """
    x0 = origin_x + tool_r
    y0 = origin_y + tool_r
    x1 = origin_x + width - tool_r
    y1 = origin_y + height - tool_r
    if x1 <= x0 or y1 <= y0:
        lines.append("(region too small for tool)")
        return

    strat = (strategy or "concentric").lower()
    step = max(0.1, tool_diameter * max(0.05, min(0.95, stepover_fraction)))

    if strat in ("zigzag", "raster"):
        lines.append(f"(Zigzag pocket stepover={step:.3f} adaptive={adaptive_stepover})")
        y = y0
        direction = 1
        first_pass = True
        usable_h = y1 - y0
        while y <= y1 + 1e-9:
            # Adaptive: smaller step near outer (start and end of range)
            if adaptive_stepover and usable_h > step * 2:
                frac = min(1.0, abs(y - (y0 + y1) / 2.0) / (usable_h / 2.0))
                local_step = step * (adaptive_outer_factor + (1.0 - adaptive_outer_factor) * (1.0 - frac))
                local_step = max(step * adaptive_outer_factor, min(step, local_step))
            else:
                local_step = step
            xb = x1 if direction > 0 else x0
            if not first_pass:
                lines.append(f"G01 Y{y:.3f} F{feed}")
            else:
                first_pass = False
            lines.append(f"G01 X{xb:.3f} F{feed}")
            y += local_step
            direction *= -1
        if abs((y - step) - y1) > 1e-6 and (y - step) < y1:
            lines.append(f"G01 Y{y1:.3f} F{feed}")
            lines.append(f"G01 X{x0 if direction > 0 else x1:.3f} F{feed}")
        return

    if strat in ("facing",):
        # Facing: zigzag with overshoot beyond the usable rectangle for full coverage
        lines.append(f"(Facing pocket stepover={step:.3f} adaptive={adaptive_stepover})")
        overshoot = tool_diameter * 0.25
        y = y0 - overshoot
        direction = 1
        first_pass = True
        y_end = y1 + overshoot
        usable = y_end - (y0 - overshoot)
        while y <= y_end + 1e-9:
            if adaptive_stepover and usable > step * 2:
                frac = min(1.0, abs(y - ((y0 - overshoot) + y_end) / 2.0) / (usable / 2.0))
                local_step = step * (adaptive_outer_factor + (1.0 - adaptive_outer_factor) * (1.0 - frac))
                local_step = max(step * adaptive_outer_factor, min(step, local_step))
            else:
                local_step = step
            xb = (x1 + overshoot) if direction > 0 else (x0 - overshoot)
            if not first_pass:
                lines.append(f"G01 Y{y:.3f} F{feed}")
            else:
                first_pass = False
                # Position to start of first pass
                lines.append(f"G01 X{x0 - overshoot:.3f} Y{y:.3f} F{feed}")
            lines.append(f"G01 X{xb:.3f} F{feed}")
            y += local_step
            direction *= -1
        return

    if strat in ("spiral", "concentric_spiral"):
        # Multi-pass concentric loops shrinking by stepover (common pocket spiral)
        # Adaptive: smaller radial pitch (inset step) near the outer boundary
        lines.append(f"(Spiral pocket stepover={step:.3f} adaptive={adaptive_stepover})")
        inset = 0.0
        max_inset = min((x1 - x0), (y1 - y0)) / 2.0
        while True:
            cx0 = x0 + inset
            cy0 = y0 + inset
            cx1 = x1 - inset
            cy1 = y1 - inset
            if cx1 <= cx0 + 1e-6 or cy1 <= cy0 + 1e-6:
                break
            if inset > 0:
                # Link from previous center-ish to new start
                lines.append(f"G01 X{cx0:.3f} Y{cy0:.3f} F{feed}")
            lines.append(f"G01 X{cx1:.3f} F{feed}")
            lines.append(f"G01 Y{cy1:.3f}")
            lines.append(f"G01 X{cx0:.3f}")
            lines.append(f"G01 Y{cy0:.3f}")
            # Adaptive local radial step: denser near outer (small inset)
            if adaptive_stepover and max_inset > step:
                frac = min(1.0, inset / max_inset)  # 0 at outer, 1 at center
                local_step = step * (adaptive_outer_factor + (1.0 - adaptive_outer_factor) * frac)
                local_step = max(step * adaptive_outer_factor, min(step, local_step))
            else:
                local_step = step
            inset += local_step
        return

    if strat in ("archimedean", "archimedes"):
        # Approximate Archimedean spiral inside the usable rectangle, clipped to bounds
        # Adaptive: variable radial pitch (smaller near outer / large r)
        lines.append(f"(Archimedean pocket stepover={step:.3f} adaptive={adaptive_stepover})")
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        max_r = min((x1 - x0), (y1 - y0)) / 2.0
        if max_r < step:
            lines.append("(region too small for spiral)")
            return
        # Start near center, spiral out with accumulated r
        theta = 0.0
        r = 0.0
        base_pitch = step
        dtheta = math.pi / 12.0  # 15 deg steps
        first = True
        max_steps = int((max_r / (base_pitch * 0.2)) * 24) + 10  # safety bound
        steps = 0
        while r <= max_r + 1e-6 and steps < max_steps:
            # Adaptive radial growth: slower near outer (high r)
            if adaptive_stepover and max_r > base_pitch:
                frac = min(1.0, r / max_r)  # 0 at center, 1 at outer
                local_pitch = base_pitch * (adaptive_outer_factor + (1.0 - adaptive_outer_factor) * (1.0 - frac))
                local_pitch = max(base_pitch * adaptive_outer_factor, min(base_pitch, local_pitch))
            else:
                local_pitch = base_pitch
            # Advance r by local_pitch * (dtheta / 2pi)
            r += local_pitch * (dtheta / (2 * math.pi))
            px = cx + r * math.cos(theta)
            py = cy + r * math.sin(theta)
            # Clip to usable rectangle
            px = max(x0, min(x1, px))
            py = max(y0, min(y1, py))
            if first:
                lines.append(f"G00 X{px:.3f} Y{py:.3f}")
                first = False
            else:
                lines.append(f"G01 X{px:.3f} Y{py:.3f} F{feed}")
            theta += dtheta
            steps += 1
        return

    if strat in ("morph", "morphing"):
        # Morphing spiral: polar spiral scaled to rectangular boundary at each angle
        # Adaptive: variable radial pitch (denser near outer / high scale)
        lines.append(f"(Morph pocket stepover={step:.3f} adaptive={adaptive_stepover})")
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        half_w = (x1 - x0) / 2.0
        half_h = (y1 - y0) / 2.0
        if half_w < step or half_h < step:
            lines.append("(region too small for morph)")
            return
        # Average outer radius for pitch calculation
        avg_r = (half_w + half_h) / 2.0
        max_turns = avg_r / step + 1.0
        max_theta = 2 * math.pi * max_turns
        dtheta = math.pi / 18.0  # 10 deg steps
        theta = 0.0
        first = True
        prev_scale = 1.0
        while theta <= max_theta + 1e-6:
            # Adaptive: slower scale reduction (more points) near outer (high scale)
            if adaptive_stepover:
                # Effective step in scale domain smaller near outer
                frac = 1.0 - prev_scale  # 0 at outer, 1 at center
                local_dscale = (1.0 / max_turns) * (adaptive_outer_factor + (1.0 - adaptive_outer_factor) * frac)
                local_dscale = max((1.0 / max_turns) * adaptive_outer_factor, local_dscale)
            else:
                local_dscale = 1.0 / max_turns
            scale = max(0.0, prev_scale - local_dscale)
            # Ray distance to rectangular boundary
            cos_t = math.cos(theta)
            sin_t = math.sin(theta)
            if abs(cos_t) < 1e-9:
                ray = half_h / abs(sin_t) if abs(sin_t) > 1e-9 else half_h
            elif abs(sin_t) < 1e-9:
                ray = half_w / abs(cos_t)
            else:
                ray = min(half_w / abs(cos_t), half_h / abs(sin_t))
            r = scale * ray
            px = cx + r * cos_t
            py = cy + r * sin_t
            # Keep inside bounds
            px = max(x0, min(x1, px))
            py = max(y0, min(y1, py))
            if first:
                lines.append(f"G00 X{px:.3f} Y{py:.3f}")
                first = False
            else:
                lines.append(f"G01 X{px:.3f} Y{py:.3f} F{feed}")
            theta += dtheta
            prev_scale = scale
            if scale <= 0.0:
                break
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
    step = max(0.1, tool_diameter * max(0.05, min(0.95, stepover_fraction)))
    usable_w = max(0.0, width - tool_diameter)
    usable_h = max(0.0, height - tool_diameter)

    if strat in ("zigzag", "raster", "facing"):
        n_passes = max(1, int(usable_h / step) + 1)
        # Facing adds a little for overshoot
        extra = usable_w * 0.1 if strat == "facing" else 0.0
        return n_passes * usable_w + usable_h + extra

    if strat in ("spiral", "concentric_spiral"):
        # Sum of perimeters of shrinking rectangles
        length = 0.0
        inset = 0.0
        while True:
            w = usable_w - 2 * inset
            h = usable_h - 2 * inset
            if w <= 0 or h <= 0:
                break
            length += 2 * (w + h)
            inset += step
        return max(10.0, length)

    if strat in ("archimedean", "archimedes", "morph", "morphing"):
        max_r = min(usable_w, usable_h) / 2.0
        turns = max(1.0, max_r / step)
        # Approximate spiral length ~ pi * r * turns (morph similar order)
        return max(10.0, math.pi * max_r * turns)

    return max(10.0, width + height + depth * 2)
