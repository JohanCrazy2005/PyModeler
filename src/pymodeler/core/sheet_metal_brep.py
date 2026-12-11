"""Optional CadQuery B-Rep bridge for sheet-metal unfold.

This module provides a lightweight optional path for true B-Rep sheet-metal
unfold when CadQuery (or build123d) is installed. It is never a hard dependency.

When CadQuery is unavailable the function returns a clear status dict and
recommends the existing pure-Python mesh / branched flat-pattern helpers.

Research: docs/research/geometry-kernel.md and docs/research/sheet-metal.md.
"""

from __future__ import annotations

from typing import Any, Dict, Sequence

from .sheet_metal import compute_flat_length


def get_cadquery_status() -> Dict[str, Any]:
    """Return availability of the optional CadQuery B-Rep bridge."""
    try:
        import cadquery as cq  # noqa: F401
        return {
            "available": True,
            "backend": "cadquery",
            "note": "CadQuery is installed. True B-Rep unfold bridge is available as a stub.",
        }
    except ImportError:
        return {
            "available": False,
            "backend": None,
            "note": (
                "CadQuery is not installed. "
                "Install with `pip install cadquery` for optional B-Rep sheet-metal support. "
                "Fall back to pure-Python mesh flat patterns (generate_branched_flat_pattern)."
            ),
        }


def unfold_simple_plate_stub(
    length: float = 50.0,
    width: float = 30.0,
    thickness: float = 1.5,
) -> Dict[str, Any]:
    """Optional CadQuery stub that creates a simple plate and reports unfold readiness.

    CadQuery does not yet expose a full Fusion-style sheet-metal unfold API in this
    bridge. The function demonstrates the optional dependency and returns a status
    dict. When CadQuery is present it builds a trivial box and returns its volume
    as proof of the kernel; otherwise it returns the fallback status.

    Always returns a dict; never raises on missing dependency.
    """
    status = get_cadquery_status()
    if not status["available"]:
        return {
            **status,
            "success": False,
            "flat_length": None,
            "volume": None,
            "fallback": "use generate_branched_flat_pattern or ContourFlangeFeature.generate_flat_pattern",
        }

    try:
        import cadquery as cq

        # Minimal solid plate (B-Rep)
        plate = cq.Workplane("XY").box(length, width, thickness)
        vol = float(plate.val().Volume()) if plate.val() else 0.0
        # Stub: no real unfold yet; report that the kernel is ready
        return {
            "available": True,
            "success": True,
            "backend": "cadquery",
            "volume": vol,
            "flat_length": length,  # trivial flat for a pure plate (no bends)
            "note": (
                "CadQuery bridge active. Created a simple plate solid. "
                "Full multi-bend B-Rep unfold is a future increment."
            ),
            "fallback": None,
        }
    except Exception as exc:  # pragma: no cover
        return {
            "available": True,
            "success": False,
            "backend": "cadquery",
            "note": f"CadQuery present but operation failed: {exc}",
            "volume": None,
            "flat_length": None,
            "fallback": "use mesh-based flat pattern helpers",
        }


def unfold_linear_chain(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float = 1.5,
    radius: float = 1.5,
    k_factor: float = 0.33,
    width: float = 30.0,
) -> Dict[str, Any]:
    """Optional CadQuery bridge for a linear multi-bend chain.

    Always computes the correct flat length via pure-Python bend allowance
    (compute_flat_length). When CadQuery is available it also builds a simple
    flat plate solid of that developed length × width × thickness and reports
    its volume. Never raises on missing dependency.

    This is a concrete step toward multi-bend B-Rep unfold: the length is real;
    the solid is still a flat plate (true folded B-Rep with bends is future work).
    """
    try:
        flat_length = float(
            compute_flat_length(
                flange_lengths, bend_angles_deg, thickness, radius, k_factor
            )
        )
    except Exception as exc:
        return {
            "available": get_cadquery_status()["available"],
            "success": False,
            "flat_length": None,
            "volume": None,
            "note": f"Flat-length calculation failed: {exc}",
            "fallback": "check flange_lengths / bend_angles_deg inputs",
        }

    status = get_cadquery_status()
    if not status["available"]:
        return {
            **status,
            "success": True,  # length is valid even without CadQuery
            "flat_length": flat_length,
            "volume": None,
            "note": (
                f"Flat length computed: {flat_length:.4f}. "
                "CadQuery not installed; solid plate not built. "
                + status.get("note", "")
            ),
            "fallback": "pure-Python flat length available; install cadquery for solid",
        }

    try:
        import cadquery as cq

        plate = cq.Workplane("XY").box(flat_length, width, thickness)
        vol = float(plate.val().Volume()) if plate.val() else 0.0
        return {
            "available": True,
            "success": True,
            "backend": "cadquery",
            "flat_length": flat_length,
            "volume": vol,
            "width": width,
            "thickness": thickness,
            "note": (
                f"CadQuery bridge active. Flat length {flat_length:.4f} "
                f"(sum of flanges + bend allowances). "
                f"Created flat plate solid of volume {vol:.4f}. "
                "True folded multi-bend B-Rep solid is a future increment."
            ),
            "fallback": None,
        }
    except Exception as exc:  # pragma: no cover
        return {
            "available": True,
            "success": False,
            "backend": "cadquery",
            "flat_length": flat_length,
            "volume": None,
            "note": f"CadQuery present but solid creation failed: {exc}",
            "fallback": "flat length still valid; use mesh helpers for geometry",
        }


def build_folded_linear_chain_approximation(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float = 1.5,
    radius: float = 1.5,
    k_factor: float = 0.33,
    width: float = 30.0,
) -> Dict[str, Any]:
    """Build a simple folded solid approximation of a linear multi-bend chain.

    Always computes the correct flat length via pure-Python bend allowance.
    When CadQuery is available, builds an approximate folded solid by unioning
    successive rectangular flange boxes positioned and rotated according to the
    bend angles (bend radius is accounted for in length but the solid itself
    uses sharp box flanges for simplicity).

    CadQuery API surface still needed for a true constant-thickness swept solid
    with rounded bends (future increment):
    - Workplane.moveTo / lineTo / radiusArc / threePointArc to construct a
      centerline path wire that includes circular bend arcs (neutral axis).
    - Workplane.rect(thickness, width) to define the constant cross-section profile.
    - .sweep(path, isFrenet=True) (or profile.sweep) to generate the solid along
      the path with consistent orientation.
    - Optional boolean union of cylindrical bend solids or .fillet for higher
      fidelity at corners.
    - Resulting Solid.Volume() for verification.

    The current approximation uses only Workplane.box + translate + rotate + union.
    Never raises on missing dependency.
    """
    try:
        flat_length = float(
            compute_flat_length(
                flange_lengths, bend_angles_deg, thickness, radius, k_factor
            )
        )
    except Exception as exc:
        return {
            "available": get_cadquery_status()["available"],
            "success": False,
            "flat_length": None,
            "volume": None,
            "note": f"Flat-length calculation failed: {exc}",
            "fallback": "check flange_lengths / bend_angles_deg inputs",
            "approximation": True,
        }

    status = get_cadquery_status()
    if not status["available"]:
        return {
            **status,
            "success": True,
            "flat_length": flat_length,
            "volume": None,
            "note": (
                f"Flat length computed: {flat_length:.4f}. "
                "CadQuery not installed; folded solid approximation not built. "
                + status.get("note", "")
            ),
            "fallback": "pure-Python flat length available; install cadquery for solid approximation",
            "approximation": True,
            "api_needed": [
                "Workplane.radiusArc / threePointArc for centerline path",
                "Workplane.rect(thickness, width) profile",
                "Workplane.sweep(path) for constant-thickness solid",
            ],
        }

    try:
        import cadquery as cq
        import math

        # Build successive flange boxes and union them
        # Simple positioning: accumulate translation and rotation about Y (width axis)
        solids = []
        x, z = 0.0, 0.0
        angle = 0.0  # degrees, rotation about Y

        for i, fl in enumerate(flange_lengths):
            # Create box centered, then move to current position and rotate
            box = cq.Workplane("XY").box(fl, width, thickness)
            # Translate so the flange starts at the current origin
            # CadQuery box is centered; shift by half length along local X
            box = box.translate((fl / 2.0, 0, 0))
            # Apply current rotation about Y axis at origin, then translate to position
            if abs(angle) > 1e-6:
                box = box.rotate((0, 0, 0), (0, 1, 0), angle)
            box = box.translate((x, 0, z))
            solids.append(box)

            # Advance position by flange length in current direction
            rad = math.radians(angle)
            x += fl * math.cos(rad)
            z += fl * math.sin(rad)

            # Apply bend if present
            if i < len(bend_angles_deg):
                ang = bend_angles_deg[i]
                # Approximate advance by bend allowance arc (simple chord)
                ba = (math.pi / 180.0) * abs(ang) * (radius + k_factor * thickness)
                mid_rad = math.radians(angle + ang / 2.0)
                x += ba * math.cos(mid_rad)
                z += ba * math.sin(mid_rad)
                angle += ang

        if not solids:
            raise ValueError("no flanges")

        result_solid = solids[0]
        for s in solids[1:]:
            result_solid = result_solid.union(s)

        vol = float(result_solid.val().Volume()) if result_solid.val() else 0.0
        return {
            "available": True,
            "success": True,
            "backend": "cadquery",
            "flat_length": flat_length,
            "volume": vol,
            "width": width,
            "thickness": thickness,
            "note": (
                f"CadQuery bridge active. Flat length {flat_length:.4f}. "
                f"Created approximate folded solid (successive flange boxes) "
                f"of volume {vol:.4f}. "
                "True constant-thickness sweep with rounded bends still needs "
                "radiusArc + sweep API (see docstring)."
            ),
            "fallback": None,
            "approximation": True,
            "api_needed": [
                "Workplane.radiusArc / threePointArc for centerline path",
                "Workplane.rect(thickness, width) profile",
                "Workplane.sweep(path) for constant-thickness solid",
            ],
        }
    except Exception as exc:  # pragma: no cover
        return {
            "available": True,
            "success": False,
            "backend": "cadquery",
            "flat_length": flat_length,
            "volume": None,
            "note": f"CadQuery present but folded solid creation failed: {exc}",
            "fallback": "flat length still valid; use mesh helpers for geometry",
            "approximation": True,
        }
