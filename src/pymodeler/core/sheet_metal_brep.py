"""Optional CadQuery B-Rep bridge for sheet-metal unfold.

This module provides a lightweight optional path for true B-Rep sheet-metal
unfold when CadQuery (or build123d) is installed. It is never a hard dependency.

When CadQuery is unavailable the function returns a clear status dict and
recommends the existing pure-Python mesh / branched flat-pattern helpers.

Research: docs/research/geometry-kernel.md and docs/research/sheet-metal.md.
"""

from __future__ import annotations

from typing import Any, Dict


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
