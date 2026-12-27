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



def slice_mesh_with_plane(mesh: Mesh, origin, normal) -> list[tuple[tuple[float, float, float], tuple[float, float, float]]]:
    """Compute intersection line segments of a mesh with a plane.

    Clips each triangular face against the plane and returns the resulting
    line segments (one per crossed face). Useful for approximate section views.
    """
    if mesh is None or not mesh.vertices or not mesh.faces:
        return []
    try:
        import numpy as np
    except ImportError:
        return []
    o = np.asarray(origin, dtype=float)
    n = np.asarray(normal, dtype=float)
    nlen = np.linalg.norm(n)
    if nlen < 1e-8:
        return []
    n = n / nlen
    segments = []
    for face in mesh.faces:
        if len(face) < 3:
            continue
        # Fan triangulation for n-gons
        for i in range(1, len(face) - 1):
            idxs = [face[0], face[i], face[i + 1]]
            pts = [np.asarray(mesh.vertices[k], dtype=float) for k in idxs]
            ds = [float(np.dot(p - o, n)) for p in pts]
            # Find crossings
            crossings = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                da, db = ds[a], ds[b]
                if da * db < 0:
                    t = da / (da - db)
                    crossings.append(pts[a] + t * (pts[b] - pts[a]))
                elif abs(da) < 1e-8:
                    crossings.append(pts[a])
            if len(crossings) >= 2:
                p1, p2 = crossings[0], crossings[1]
                if np.linalg.norm(p1 - p2) > 1e-6:
                    segments.append((tuple(p1.tolist()), tuple(p2.tolist())))
    return segments


def shop_drawing_summary(part: Part) -> dict[str, Any]:
    """Return a dict summarizing the shop-drawing content for a Part.

    Includes dimensions in both display units and mm, edge count, and flags
    indicating which optional drawing elements are present by default.
    """
    mesh = getattr(part, "_body", None) or getattr(part, "body", None)
    width_mm, depth_mm, height_mm = _mesh_bbox(mesh)
    unit = get_display_unit()
    unique = 0
    if mesh is not None and hasattr(mesh, "get_unique_edges"):
        try:
            unique = len(mesh.get_unique_edges())
        except Exception:
            unique = 0

    return {
        "part_name": getattr(part, "name", "Part"),
        "views": ["top", "front", "right", "isometric"],
        "has_body": mesh is not None and bool(getattr(mesh, "vertices", None)),
        "dimensions": {
            "width": to_display(width_mm, unit),
            "depth": to_display(depth_mm, unit),
            "height": to_display(height_mm, unit),
        },
        "dimensions_mm": {
            "width": width_mm,
            "depth": depth_mm,
            "height": height_mm,
        },
        "unique_edge_count": unique,
        "display_unit": unit,
        "has_scale_bar": True,
        "has_section_view": True,
        "has_isometric": True,
        "has_centerlines": True,
        "has_sheet_border": True,
    }


def export_part_shop_drawing(
    part: Part,
    path: str | Path,
    *,
    include_title_block: bool = True,
    title_block_info: Optional[dict[str, Any]] = None,
    include_projected_edges: bool = True,
    include_scale_bar: bool = True,
    include_section_view: bool = True,
    include_isometric: bool = True,
    include_centerlines: bool = True,
    include_sheet_border: bool = True,
    hidden_line_removal: bool = False,
) -> None:
    """Export a simple multi-view shop drawing DXF for the given Part.

    Orthographic views (top/front/right) include overall dimensions.
    Optional projected mesh edges (with simple HLR), section view with
    hatching, isometric label, centerlines, scale bar, title block, and
    sheet border.
    """
    path = Path(path)
    mesh = getattr(part, "_body", None) or getattr(part, "body", None)
    width_mm, depth_mm, height_mm = _mesh_bbox(mesh)
    mins = _mesh_mins(mesh)
    unit = get_display_unit()
    scale = 1.0  # 1:1 in mm for simplicity; display conversion only for text

    doc = ezdxf.new(dxfversion="R2010")
    msp = doc.modelspace()

    # Layers (only those that will actually be used)
    base_layers = [
        ("VIEW", 7),
        ("EDGES", 8),
        ("DIMS", 3),
        ("SECTION", 1),
        ("SHEET", 9),
        ("SCALE", 6),
    ]
    if include_isometric:
        base_layers.append(("ISOMETRIC", 5))
    if include_centerlines:
        base_layers.append(("CENTER", 4))
    if include_title_block:
        base_layers.append(("TITLEBLOCK", 2))
    for name, color in base_layers:
        if name not in doc.layers:
            doc.layers.add(name, color=color)

    # Layout origins (chosen so section and iso do not overlap)
    top_origin = (60.0, 220.0)
    front_origin = (60.0, 100.0)
    right_origin = (220.0, 100.0)
    iso_origin = (380.0, 180.0)
    section_origin = (380.0, 40.0)

    def add_text(x: float, y: float, content: str, layer: str = "VIEW", height: float = 5.0) -> None:
        msp.add_text(
            content,
            dxfattribs={"layer": layer, "height": height},
        ).set_placement((x, y), align=TextEntityAlignment.LEFT)

    def add_line(p1: tuple[float, float], p2: tuple[float, float], layer: str = "VIEW") -> None:
        msp.add_line(p1, p2, dxfattribs={"layer": layer})

    def add_box(origin: tuple[float, float], w: float, h: float, layer: str = "VIEW") -> None:
        ox, oy = origin
        pts = [(ox, oy), (ox + w, oy), (ox + w, oy + h), (ox, oy + h)]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})

    # --- Orthographic views ---
    views = [
        ("top", top_origin, width_mm, depth_mm, "TOP"),
        ("front", front_origin, width_mm, height_mm, "FRONT"),
        ("right", right_origin, depth_mm, height_mm, "RIGHT"),
    ]

    for view_name, origin, vw, vh, label in views:
        add_text(origin[0], origin[1] + vh + 8, label, "VIEW")
        add_box(origin, vw, vh, "VIEW")

        # Dimensions
        dim_w = _format_dim_text(to_display(vw, unit), unit)
        dim_h = _format_dim_text(to_display(vh, unit), unit)
        add_text(origin[0], origin[1] - 12, dim_w, "DIMS")
        add_text(origin[0] - 25, origin[1] + vh / 2, dim_h, "DIMS")

        # Centerlines
        if include_centerlines:
            cx = origin[0] + vw / 2
            cy = origin[1] + vh / 2
            add_line((origin[0] - 5, cy), (origin[0] + vw + 5, cy), "CENTER")
            add_line((cx, origin[1] - 5), (cx, origin[1] + vh + 5), "CENTER")

        # Projected edges
        if include_projected_edges and mesh is not None:
            segs = _project_edges(
                mesh, view_name, origin, mins, scale, hidden_line_removal
            )
            for p1, p2 in segs:
                add_line(p1, p2, "EDGES")

    # --- Isometric ---
    if include_isometric:
        add_text(iso_origin[0], iso_origin[1] + 40, "ISOMETRIC", "ISOMETRIC")
        # Simple diamond placeholder
        add_box(iso_origin, 60, 40, "ISOMETRIC")

    # --- Section view ---
    if include_section_view:
        sx, sy = section_origin
        sw, sh = width_mm, height_mm
        add_text(sx, sy + sh + 8, "SECTION A-A", "SECTION")
        add_box((sx, sy), sw, sh, "SECTION")

        # Real section geometry when a body exists (slice at mid-depth)
        if mesh is not None and mesh.vertices:
            try:
                # Mid-plane along Y (depth)
                mid_y = mins[1] + depth_mm * 0.5
                segs = slice_mesh_with_plane(mesh, origin=(0, mid_y, 0), normal=(0, 1, 0))
                for p1, p2 in segs:
                    # Project to XZ (front-like) relative to mins
                    a = (sx + (p1[0] - mins[0]) * scale, sy + (p1[2] - mins[2]) * scale)
                    b = (sx + (p2[0] - mins[0]) * scale, sy + (p2[2] - mins[2]) * scale)
                    if abs(a[0] - b[0]) > 1e-4 or abs(a[1] - b[1]) > 1e-4:
                        add_line(a, b, "SECTION")
            except Exception:
                pass

        # Dense hatch lines (behind the section outline)
        hatch_count = 8
        for i in range(hatch_count):
            t = (i + 0.5) / hatch_count
            y = sy + t * sh
            add_line((sx + 2, y), (sx + sw - 2, y), "SECTION")

        # Arrows
        add_line((sx - 15, sy + sh / 2), (sx - 2, sy + sh / 2), "SECTION")
        add_line((sx - 2, sy + sh / 2), (sx - 6, sy + sh / 2 + 3), "SECTION")
        add_line((sx - 2, sy + sh / 2), (sx - 6, sy + sh / 2 - 3), "SECTION")

        # Dimension labels
        add_text(sx, sy - 12, _format_dim_text(to_display(sw, unit), unit), "SECTION")
        add_text(sx + sw + 5, sy + sh / 2, _format_dim_text(to_display(sh, unit), unit), "SECTION")

    # --- Scale bar ---
    if include_scale_bar:
        bx, by = 60.0, 20.0
        bar_len = 50.0
        add_line((bx, by), (bx + bar_len, by), "SCALE")
        add_line((bx, by - 2), (bx, by + 2), "SCALE")
        add_line((bx + bar_len, by - 2), (bx + bar_len, by + 2), "SCALE")
        add_text(bx, by - 10, f"0 {unit}", "SCALE", 3.0)
        add_text(bx + bar_len - 10, by - 10, f"{to_display(bar_len, unit):.0f} {unit}", "SCALE", 3.0)

    # --- Sheet border ---
    if include_sheet_border:
        margin = 10.0
        sheet_w, sheet_h = 550.0, 350.0
        add_box((margin, margin), sheet_w - 2 * margin, sheet_h - 2 * margin, "SHEET")

    # --- Title block ---
    if include_title_block:
        info = title_block_info or {}
        tb_x, tb_y = 350.0, 20.0
        add_box((tb_x, tb_y), 180, 50, "TITLEBLOCK")
        add_text(tb_x + 5, tb_y + 40, f"SHOP DRAWING: {getattr(part, 'name', 'Part')}", "TITLEBLOCK", 4.0)
        add_text(tb_x + 5, tb_y + 30, f"Drawn by: {info.get('drawn_by', 'PyModeler')}", "TITLEBLOCK", 3.5)
        add_text(tb_x + 5, tb_y + 22, f"Rev: {info.get('revision', 'A')}", "TITLEBLOCK", 3.5)
        add_text(tb_x + 5, tb_y + 14, f"Material: {info.get('material', '—')}", "TITLEBLOCK", 3.5)
        add_text(tb_x + 5, tb_y + 6, f"Scale: {info.get('scale', '1:1')}", "TITLEBLOCK", 3.5)
        if info.get("notes"):
            add_text(tb_x + 90, tb_y + 20, str(info["notes"])[:40], "TITLEBLOCK", 3.0)
        add_text(tb_x + 90, tb_y + 6, date.today().isoformat(), "TITLEBLOCK", 3.0)

    doc.saveas(path)
