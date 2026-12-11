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
