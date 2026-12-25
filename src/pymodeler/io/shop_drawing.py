"""Shop-drawing stubs: dimensioned orthographic 2D views from a Part.

Generates a simple multi-view DXF (top / front / right) with overall
bounding-box dimensions. Optionally overlays projected mesh edges
(wireframe orthographic projections) on the views. Useful manufacturing
hand-off stub until full hidden-line / true projected-edge drawings exist.

Uses ezdxf (already a project dependency).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Optional

import ezdxf
from ezdxf.enums import TextEntityAlignment

from pymodeler.core.mesh import Mesh
from pymodeler.core.part import Part
from pymodeler.core.display_units import get_display_unit, to_display, unit_suffix


def _mesh_bbox(mesh: Optional[Mesh]) -> tuple[float, float, float]:
    """Return (width_x, depth_y, height_z) of the mesh AABB, or a default box."""
    if mesh is None or not getattr(mesh, "vertices", None):
        return 100.0, 60.0, 40.0  # sensible default for empty part
    if hasattr(mesh, "get_aabb_size"):
        sizes = mesh.get_aabb_size()
        return float(sizes[0]), float(sizes[1]), float(sizes[2])
    # Fallback for older meshes
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    zs = [v[2] for v in mesh.vertices]
    return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)


def _format_dim_text(value: float, unit: str) -> str:
    """Format a dimension value with unit suffix and sensible precision."""
    if unit == "in":
        # Inches: show up to 3 decimals, strip trailing zeros
        text = f"{value:.3f}".rstrip("0").rstrip(".")
    else:
        # mm: show up to 1 decimal if needed, else integer
        if abs(value - round(value)) < 1e-3:
            text = f"{int(round(value))}"
        else:
            text = f"{value:.1f}".rstrip("0").rstrip(".")
    return f"{text} {unit}"



def _mesh_mins(mesh: Optional[Mesh]) -> tuple[float, float, float]:
    """Return (min_x, min_y, min_z) of the mesh, or zeros for empty."""
    if mesh is None or not getattr(mesh, "vertices", None):
        return 0.0, 0.0, 0.0
    if hasattr(mesh, "get_aabb"):
        mins, _ = mesh.get_aabb()
        return float(mins[0]), float(mins[1]), float(mins[2])
    # Fallback
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    zs = [v[2] for v in mesh.vertices]
    return min(xs), min(ys), min(zs)


def _is_edge_visible(mesh: Mesh, edge: tuple[int, int], view: str) -> bool:
    """Simple orthographic visibility test for an edge.

    An edge is considered visible if at least one adjacent face is front-facing
    relative to the view direction. This is a lightweight hidden-line removal
    approximation (no true ray casting or exact silhouette computation).

    View directions (looking toward the origin of the view plane):
      - top:   looking down -Z  → front faces have normal.z > 0
      - front: looking down -Y  → front faces have normal.y > 0
      - right: looking down -X  → front faces have normal.x > 0
    """
    try:
        ef = mesh.edge_face_map()
    except Exception:
        return True  # fall back to drawing everything
    face_indices = ef.get(edge, [])
    if not face_indices:
        return True

    view_axis = {"top": 2, "front": 1, "right": 0}.get(view)
    if view_axis is None:
        return True

    for fi in face_indices:
        try:
            n = mesh.compute_face_normal(fi)
        except Exception:
            continue
        if n[view_axis] > 0.05:  # small threshold to avoid grazing faces
            return True
    return False


def _project_edges(
    mesh: Mesh,
    view: str,
    origin: tuple[float, float],
    mins: tuple[float, float, float],
    scale: float = 1.0,
    hidden_line_removal: bool = False,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Project unique mesh edges onto the given orthographic view plane.

    view: 'top' (XY), 'front' (XZ), 'right' (YZ)
    Returns list of ((x1,y1), (x2,y2)) in sheet coordinates.
    Degenerate (zero-length) projections are skipped.
    When hidden_line_removal is True, edges whose adjacent faces are all
    back-facing relative to the view are omitted (simple HLR approximation).
    """
    if not mesh.vertices or not mesh.faces:
        return []
    min_x, min_y, min_z = mins
    ox, oy = origin
    segments: list[tuple[tuple[float, float], tuple[float, float]]] = []
    try:
        edges = mesh.get_unique_edges()
    except Exception:
        return []
    for a, b in edges:
        edge = (min(a, b), max(a, b))
        if hidden_line_removal and not _is_edge_visible(mesh, edge, view):
            continue
        va = mesh.vertices[a]
        vb = mesh.vertices[b]
        if view == "top":  # XY
            p1 = (ox + (va[0] - min_x) * scale, oy + (va[1] - min_y) * scale)
            p2 = (ox + (vb[0] - min_x) * scale, oy + (vb[1] - min_y) * scale)
        elif view == "front":  # XZ
            p1 = (ox + (va[0] - min_x) * scale, oy + (va[2] - min_z) * scale)
            p2 = (ox + (vb[0] - min_x) * scale, oy + (vb[2] - min_z) * scale)
        elif view == "right":  # YZ
            p1 = (ox + (va[1] - min_y) * scale, oy + (va[2] - min_z) * scale)
            p2 = (ox + (vb[1] - min_y) * scale, oy + (vb[2] - min_z) * scale)
        else:
            continue
        # Skip zero-length projections
        if abs(p1[0] - p2[0]) < 1e-6 and abs(p1[1] - p2[1]) < 1e-6:
            continue
        segments.append((p1, p2))
    return segments
