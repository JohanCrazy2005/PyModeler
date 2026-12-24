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


def _project_edges(
    mesh: Mesh,
    view: str,
    origin: tuple[float, float],
    mins: tuple[float, float, float],
    scale: float = 1.0,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Project unique mesh edges onto the given orthographic view plane.

    view: 'top' (XY), 'front' (XZ), 'right' (YZ)
    Returns list of ((x1,y1), (x2,y2)) in sheet coordinates.
    Degenerate (zero-length) projections are skipped.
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


def _project_isometric(
    mesh: Mesh,
    origin: tuple[float, float],
    mins: tuple[float, float, float],
    scale: float = 1.0,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Simple 30-degree isometric projection of mesh edges.

    Uses a basic isometric transform (cos30 / sin30) centered on the AABB.
    Returns projected line segments in sheet coordinates.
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
    cos30 = 0.86602540378
    sin30 = 0.5
    for a, b in edges:
        va = mesh.vertices[a]
        vb = mesh.vertices[b]
        # Relative to mins
        rx1, ry1, rz1 = (va[0] - min_x) * scale, (va[1] - min_y) * scale, (va[2] - min_z) * scale
        rx2, ry2, rz2 = (vb[0] - min_x) * scale, (vb[1] - min_y) * scale, (vb[2] - min_z) * scale
        # Simple isometric: x' = (x - y) * cos30, y' = (x + y) * sin30 + z
        p1 = (ox + (rx1 - ry1) * cos30, oy + (rx1 + ry1) * sin30 + rz1)
        p2 = (ox + (rx2 - ry2) * cos30, oy + (rx2 + ry2) * sin30 + rz2)
        if abs(p1[0] - p2[0]) < 1e-6 and abs(p1[1] - p2[1]) < 1e-6:
            continue
        segments.append((p1, p2))
    return segments


def _add_title_block(
    msp: Any,
    *,
    origin: tuple[float, float],
    width: float,
    height: float,
    part_name: str,
    sheet_info: Optional[dict[str, str]] = None,
) -> None:
    """Draw a simple ANSI-style title block in the lower-right of the sheet.

    Layers used: TITLEBLOCK (border + fields), TEXT (labels).
    """
    ox, oy = origin
    info = {
        "title": part_name,
        "drawn_by": "PyModeler",
        "date": date.today().isoformat(),
        "scale": "1:1",
        "sheet": "1/1",
        "revision": "A",
        "material": "",
        "notes": "Shop drawing stub – overall dimensions + projected edges",
    }
    if sheet_info:
        info.update({k: str(v) for k, v in sheet_info.items() if v is not None})

    # Outer border
    msp.add_lwpolyline(
        [
            (ox, oy),
            (ox + width, oy),
            (ox + width, oy + height),
            (ox, oy + height),
        ],
        close=True,
        dxfattribs={"layer": "TITLEBLOCK", "lineweight": 50},
    )

    # Horizontal divider lines (simple 3-row layout)
    row_h = height / 3.0
    for i in (1, 2):
        y = oy + i * row_h
        msp.add_line(
            (ox, y),
            (ox + width, y),
            dxfattribs={"layer": "TITLEBLOCK"},
        )

    # Vertical split for left/right columns in middle and bottom rows
    mid_x = ox + width * 0.55
    msp.add_line(
        (mid_x, oy),
        (mid_x, oy + 2 * row_h),
        dxfattribs={"layer": "TITLEBLOCK"},
    )

    # Labels / values (TEXT layer)
    text_h = min(3.5, row_h * 0.35)
    pad = 2.0

    # Top row: title (spans full width)
    msp.add_text(
        info["title"],
        dxfattribs={"layer": "TEXT", "height": text_h * 1.3},
    ).set_placement(
        (ox + pad, oy + 2 * row_h + pad),
        align=TextEntityAlignment.LEFT,
    )
    msp.add_text(
        "TITLE",
        dxfattribs={"layer": "TEXT", "height": text_h * 0.7},
    ).set_placement(
        (ox + pad, oy + height - pad - text_h * 0.7),
        align=TextEntityAlignment.LEFT,
    )

    # Middle row left: drawn by / date
    msp.add_text(
        f"Drawn: {info['drawn_by']}",
        dxfattribs={"layer": "TEXT", "height": text_h},
    ).set_placement(
        (ox + pad, oy + row_h + pad),
        align=TextEntityAlignment.LEFT,
    )
    msp.add_text(
        f"Date: {info['date']}",
        dxfattribs={"layer": "TEXT", "height": text_h},
    ).set_placement(
        (ox + pad, oy + row_h + pad + text_h * 1.4),
        align=TextEntityAlignment.LEFT,
    )

    # Middle row right: scale / sheet
    msp.add_text(
        f"Scale: {info['scale']}",
        dxfattribs={"layer": "TEXT", "height": text_h},
    ).set_placement(
        (mid_x + pad, oy + row_h + pad),
        align=TextEntityAlignment.LEFT,
    )
    msp.add_text(
        f"Sheet: {info['sheet']}",
        dxfattribs={"layer": "TEXT", "height": text_h},
    ).set_placement(
        (mid_x + pad, oy + row_h + pad + text_h * 1.4),
        align=TextEntityAlignment.LEFT,
    )

    # Bottom row left: revision / material
    msp.add_text(
        f"Rev: {info['revision']}",
        dxfattribs={"layer": "TEXT", "height": text_h},
    ).set_placement(
        (ox + pad, oy + pad),
        align=TextEntityAlignment.LEFT,
    )
    if info.get("material"):
        msp.add_text(
            f"Mat: {info['material']}",
            dxfattribs={"layer": "TEXT", "height": text_h},
        ).set_placement(
            (ox + pad, oy + pad + text_h * 1.4),
            align=TextEntityAlignment.LEFT,
        )

    # Bottom row right: notes (truncated if long)
    notes = info.get("notes") or ""
    if len(notes) > 48:
        notes = notes[:45] + "..."
    msp.add_text(
        notes,
        dxfattribs={"layer": "TEXT", "height": text_h * 0.9},
    ).set_placement(
        (mid_x + pad, oy + pad),
        align=TextEntityAlignment.LEFT,
    )


def _add_section_view(
    msp: Any,
    *,
    origin: tuple[float, float],
    width: float,
    height: float,
    label: str = "A-A",
    unit: str = "mm",
    dim_width: Optional[float] = None,
    dim_height: Optional[float] = None,
) -> None:
    """Draw a richer section view rectangle with ANSI-style hatching and dimension labels.

    Stub section (AABB of the cut) until true section geometry from a kernel is available.
    Adds dense 45-degree hatch lines clipped to the rectangle, overall dimension labels,
    cutting-plane arrows, and the section label.
    """
    ox, oy = origin
    # Section outline
    msp.add_lwpolyline(
        [
            (ox, oy),
            (ox + width, oy),
            (ox + width, oy + height),
            (ox, oy + height),
        ],
        close=True,
        dxfattribs={"layer": "SECTION", "lineweight": 40},
    )

    # Denser 45-degree hatch lines (ANSI-style material fill cue)
    spacing = max(5.0, min(width, height) * 0.18)
    # Lines of slope +1, starting from bottom edge and left edge
    # Bottom starts
    num_bottom = max(1, int(width / spacing))
    for i in range(1, num_bottom + 1):
        x_start = ox + i * (width / (num_bottom + 1))
        # Ray up-right until top or right
        s_top = (oy + height - oy) / 1.0  # dy=1
        x_top = x_start + s_top
        if ox <= x_top <= ox + width:
            msp.add_line((x_start, oy), (x_top, oy + height), dxfattribs={"layer": "SECTION"})
        else:
            # Hits right first
            s_right = (ox + width - x_start) / 1.0
            y_right = oy + s_right
            if oy <= y_right <= oy + height:
                msp.add_line((x_start, oy), (ox + width, y_right), dxfattribs={"layer": "SECTION"})
    # Left starts (additional lines that don't start on bottom)
    num_left = max(1, int(height / spacing))
    for i in range(1, num_left + 1):
        y_start = oy + i * (height / (num_left + 1))
        s_right = (ox + width - ox) / 1.0
        y_right = y_start + s_right
        if oy <= y_right <= oy + height:
            msp.add_line((ox, y_start), (ox + width, y_right), dxfattribs={"layer": "SECTION"})
        else:
            s_top = (oy + height - y_start) / 1.0
            x_top = ox + s_top
            if ox <= x_top <= ox + width:
                msp.add_line((ox, y_start), (x_top, oy + height), dxfattribs={"layer": "SECTION"})

    # Section label
    msp.add_text(
        f"SECTION {label}",
        dxfattribs={"layer": "TEXT", "height": 3.0},
    ).set_placement((ox, oy + height + 6), align=TextEntityAlignment.LEFT)

    # Dimensioned labels (overall width / height of the section AABB)
    dw = dim_width if dim_width is not None else width
    dh = dim_height if dim_height is not None else height
    dim_h = 2.6
    # Width label under the section
    msp.add_text(
        _format_dim_text(dw, unit),
        dxfattribs={"layer": "TEXT", "height": dim_h},
    ).set_placement(
        (ox + width / 2.0, oy - 6.0),
        align=TextEntityAlignment.CENTER,
    )
    # Height label to the left of the section
    msp.add_text(
        _format_dim_text(dh, unit),
        dxfattribs={"layer": "TEXT", "height": dim_h},
    ).set_placement(
        (ox - 8.0, oy + height / 2.0),
        align=TextEntityAlignment.RIGHT,
    )

    # Cutting plane arrows (simple triangles via lines)
    arrow = 5.0
    mid_y = oy + height / 2.0
    msp.add_line((ox - arrow, mid_y), (ox, mid_y), dxfattribs={"layer": "SECTION"})
    msp.add_line((ox, mid_y), (ox - arrow * 0.55, mid_y + arrow * 0.35), dxfattribs={"layer": "SECTION"})
    msp.add_line((ox, mid_y), (ox - arrow * 0.55, mid_y - arrow * 0.35), dxfattribs={"layer": "SECTION"})
    # Small "A" markers near the arrows
    msp.add_text(
        "A",
        dxfattribs={"layer": "TEXT", "height": 2.2},
    ).set_placement((ox - arrow - 3.0, mid_y + 1.0), align=TextEntityAlignment.RIGHT)


def _add_scale_bar(
    msp: Any,
    *,
    origin: tuple[float, float],
    length: float,
    unit: str,
    num_ticks: int = 5,
) -> None:
    """Draw a simple horizontal scale bar with tick marks and labels.

    Places a bar of the given length with evenly spaced ticks and numeric
    labels. Adds a unit caption at the end.
    """
    ox, oy = origin
    # Main bar
    msp.add_line(
        (ox, oy),
        (ox + length, oy),
        dxfattribs={"layer": "SCALEBAR", "lineweight": 30},
    )

    # Tick marks and labels
    tick_height = max(2.0, length * 0.04)
    label_height = max(2.0, length * 0.035)
    for i in range(num_ticks + 1):
        x = ox + (length * i / num_ticks)
        # Tick
        msp.add_line(
            (x, oy - tick_height / 2),
            (x, oy + tick_height / 2),
            dxfattribs={"layer": "SCALEBAR"},
        )
        # Label
        label_val = length * i / num_ticks
        label_text = _format_dim_text(label_val, unit).split()[0]  # number only
        msp.add_text(
            label_text,
            dxfattribs={"layer": "TEXT", "height": label_height},
        ).set_placement(
            (x, oy - tick_height - label_height * 0.5),
            align=TextEntityAlignment.CENTER,
        )

    # Unit caption
    caption = f"Scale bar ({unit})"
    msp.add_text(
        caption,
        dxfattribs={"layer": "TEXT", "height": label_height * 0.9},
    ).set_placement(
        (ox + length + 4.0, oy - label_height * 0.3),
        align=TextEntityAlignment.LEFT,
    )


def _add_centerlines(
    msp: Any,
    origin: tuple[float, float],
    width: float,
    height: float,
    extension: float = 4.0,
) -> None:
    """Draw simple center lines (horizontal + vertical) through the view center.

    Lines extend slightly beyond the view bounds. Drawn on the CENTER layer.
    Common shop-drawing aid for symmetry reference.
    """
    ox, oy = origin
    cx = ox + width / 2.0
    cy = oy + height / 2.0
    # Horizontal centerline
    msp.add_line(
        (ox - extension, cy),
        (ox + width + extension, cy),
        dxfattribs={"layer": "CENTER"},
    )
    # Vertical centerline
    msp.add_line(
        (cx, oy - extension),
        (cx, oy + height + extension),
        dxfattribs={"layer": "CENTER"},
    )


def export_part_shop_drawing(
    part: Part,
    path: str | Path,
    *,
    include_dimensions: bool = True,
    include_title_block: bool = True,
    title_block_info: Optional[dict[str, str]] = None,
    include_projected_edges: bool = True,
    include_scale_bar: bool = True,
    include_section_view: bool = True,
    include_isometric: bool = True,
    include_centerlines: bool = True,
    display_units: bool = True,
) -> None:
    """Export a simple three-view shop drawing of the part as DXF.

    Layout (X horizontal):
      - Top view  (XY) at x=0
      - Front view (XZ) at x = width + gap
      - Right view (YZ) at x = width + depth + 2*gap
      - Optional isometric view further right

    Overall dimensions are added as linear DIMENSION entities when requested.
    An optional ANSI-style title block is drawn below the views when
    ``include_title_block`` is True.

    When ``include_projected_edges`` is True (default) and a body mesh exists,
    unique mesh edges are orthographically projected onto each view plane and
    drawn as LINE entities on the VIEWS layer (in addition to the AABB outline).
    Falls back to AABB rectangles only when no usable edges are available.

    Optional isometric view uses a simple 30-degree projection of edges.
    Optional center lines (crosshairs) are drawn on orthographic views when requested.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    body = part.body  # triggers recompute if needed
    w_mm, d_mm, h_mm = _mesh_bbox(body)
    mins_mm = _mesh_mins(body)

    # Optional scaling to preferred display units (base remains mm)
    unit = get_display_unit() if display_units else "mm"
    scale = 1.0 / 25.4 if unit == "in" else 1.0
    w, d, h = w_mm * scale, d_mm * scale, h_mm * scale
    mins = (mins_mm[0] * scale, mins_mm[1] * scale, mins_mm[2] * scale)
    gap = max(w, d, h) * 0.3 + (20.0 * scale if scale != 1 else 20.0)
    suffix = unit_suffix(unit).strip()

    doc = ezdxf.new(setup=True)
    msp = doc.modelspace()

    # Layers
    doc.layers.add("VIEWS", color=7)
    doc.layers.add("DIMENSIONS", color=1)
    doc.layers.add("TEXT", color=3)
    if include_title_block:
        doc.layers.add("TITLEBLOCK", color=5)
    if include_scale_bar:
        doc.layers.add("SCALEBAR", color=4)
    if include_section_view:
        doc.layers.add("SECTION", color=6)
    if include_isometric:
        doc.layers.add("ISOMETRIC", color=8)
    if include_centerlines:
        doc.layers.add("CENTER", color=2)
    doc.layers.add("SHEET", color=7)  # outer border / sheet frame

    # Title (always present as a simple header; title block is richer)
    msp.add_text(
        f"{part.name} – Shop Drawing (stub)",
        dxfattribs={"layer": "TEXT", "height": 5.0},
    ).set_placement((0, h + gap + 10), align=TextEntityAlignment.LEFT)

    # ----- Top view (XY) -----
    x0, y0 = 0.0, 0.0
    # Always draw AABB outline for clear overall extent
    msp.add_lwpolyline(
        [(x0, y0), (x0 + w, y0), (x0 + w, y0 + d), (x0, y0 + d)],
        close=True,
        dxfattribs={"layer": "VIEWS"},
    )
    if include_projected_edges and body is not None:
        for (p1, p2) in _project_edges(body, "top", (x0, y0), mins, scale):
            msp.add_line(p1, p2, dxfattribs={"layer": "VIEWS"})
    msp.add_text("TOP", dxfattribs={"layer": "TEXT", "height": 3.0}).set_placement(
        (x0, y0 + d + 5), align=TextEntityAlignment.LEFT
    )

    if include_centerlines:
        _add_centerlines(msp, (x0, y0), w, d)

    # ----- Front view (XZ) -----
    x1 = x0 + w + gap
    msp.add_lwpolyline(
        [(x1, y0), (x1 + w, y0), (x1 + w, y0 + h), (x1, y0 + h)],
        close=True,
        dxfattribs={"layer": "VIEWS"},
    )
    if include_projected_edges and body is not None:
        for (p1, p2) in _project_edges(body, "front", (x1, y0), mins, scale):
            msp.add_line(p1, p2, dxfattribs={"layer": "VIEWS"})
    msp.add_text("FRONT", dxfattribs={"layer": "TEXT", "height": 3.0}).set_placement(
        (x1, y0 + h + 5), align=TextEntityAlignment.LEFT
    )

    if include_centerlines:
        _add_centerlines(msp, (x1, y0), w, h)

    # ----- Right view (YZ) -----
    x2 = x1 + w + gap
    msp.add_lwpolyline(
        [(x2, y0), (x2 + d, y0), (x2 + d, y0 + h), (x2, y0 + h)],
        close=True,
        dxfattribs={"layer": "VIEWS"},
    )
    if include_projected_edges and body is not None:
        for (p1, p2) in _project_edges(body, "right", (x2, y0), mins, scale):
            msp.add_line(p1, p2, dxfattribs={"layer": "VIEWS"})
    msp.add_text("RIGHT", dxfattribs={"layer": "TEXT", "height": 3.0}).set_placement(
        (x2, y0 + h + 5), align=TextEntityAlignment.LEFT
    )

    if include_centerlines:
        _add_centerlines(msp, (x2, y0), d, h)

    # Place isometric and section views so they never overlap.
    # Isometric sits immediately right of the right view; section sits further right.
    next_x = x2 + d + gap
    if include_isometric and body is not None and include_projected_edges:
        iso_origin = (next_x, y0)
        for (p1, p2) in _project_isometric(body, iso_origin, mins, scale):
            msp.add_line(p1, p2, dxfattribs={"layer": "ISOMETRIC"})
        msp.add_text("ISOMETRIC", dxfattribs={"layer": "TEXT", "height": 3.0}).set_placement(
            (iso_origin[0], iso_origin[1] + max(h, d) + 5), align=TextEntityAlignment.LEFT
        )
        # Approximate width used by isometric (simple projection extent)
        next_x += max(w, d) + gap

    if include_section_view:
        sec_w = d
        sec_h = h
        sec_origin = (next_x, y0)
        _add_section_view(
            msp,
            origin=sec_origin,
            width=sec_w,
            height=sec_h,
            label="A-A",
            unit=unit,
            dim_width=sec_w,
            dim_height=sec_h,
        )
        next_x += sec_w + gap

    # Simple outer sheet border encompassing all views (with margin)
    sheet_margin = 30.0
    sheet_right = max(next_x, x2 + d) + sheet_margin
    sheet_top = max(h, d) + gap + 40.0
    sheet_bottom = y0 - 80.0  # leave room for dims / scale bar / title block
    msp.add_lwpolyline(
        [
            (-sheet_margin, sheet_bottom),
            (sheet_right, sheet_bottom),
            (sheet_right, sheet_top),
            (-sheet_margin, sheet_top),
        ],
        close=True,
        dxfattribs={"layer": "SHEET", "lineweight": 70},
    )

    if include_dimensions:
        # Width on top view
        dim = msp.add_linear_dim(
            base=(x0 + w / 2, y0 - 15),
            p1=(x0, y0),
            p2=(x0 + w, y0),
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.set_text(_format_dim_text(w, unit))
        dim.render()

        # Depth on top view
        dim = msp.add_linear_dim(
            base=(x0 - 15, y0 + d / 2),
            p1=(x0, y0),
            p2=(x0, y0 + d),
            angle=90,
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.set_text(_format_dim_text(d, unit))
        dim.render()

        # Height on front view
        dim = msp.add_linear_dim(
            base=(x1 - 15, y0 + h / 2),
            p1=(x1, y0),
            p2=(x1, y0 + h),
            angle=90,
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.set_text(_format_dim_text(h, unit))
        dim.render()

        # Width on front (redundant but clear)
        dim = msp.add_linear_dim(
            base=(x1 + w / 2, y0 - 15),
            p1=(x1, y0),
            p2=(x1 + w, y0),
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.set_text(_format_dim_text(w, unit))
        dim.render()

    if include_title_block:
        # Place title block below and to the right of the views
        tb_width = max(180.0, (x2 + d) * 0.45)
        tb_height = 45.0
        tb_origin = (max(0.0, x2 + d - tb_width), y0 - 15 - tb_height - 25)
        info = dict(title_block_info or {})
        if "notes" not in info:
            info["notes"] = f"Shop drawing stub – overall dimensions + projected edges ({suffix})"
        else:
            info["notes"] = info["notes"] + f" ({suffix})"
        _add_title_block(
            msp,
            origin=tb_origin,
            width=tb_width,
            height=tb_height,
            part_name=part.name,
            sheet_info=info,
        )

    if include_scale_bar:
        # Place a scale bar below the top view, left side
        default_len = 50.0 if unit == "mm" else 2.0
        # Clamp to a sensible fraction of the view width
        max_len = max(w, 20.0) * 0.6
        bar_len = min(default_len, max_len)
        if bar_len < (10.0 if unit == "mm" else 0.5):
            bar_len = 10.0 if unit == "mm" else 0.5
        bar_origin = (x0, y0 - 40.0)
        _add_scale_bar(
            msp,
            origin=bar_origin,
            length=bar_len,
            unit=unit,
        )

    # Section view is now placed earlier (non-overlapping with isometric).

    doc.saveas(path)


def shop_drawing_summary(part: Part, *, display_units: bool = True) -> dict:
    """Return a dict describing the generated views (for tests / UI)."""
    body = part.body
    w_mm, d_mm, h_mm = _mesh_bbox(body)
    unit = get_display_unit() if display_units else "mm"
    scale = 1.0 / 25.4 if unit == "in" else 1.0
    w, d, h = w_mm * scale, d_mm * scale, h_mm * scale
    edge_count = 0
    if body is not None and body.faces:
        try:
            edge_count = len(body.get_unique_edges())
        except Exception:
            edge_count = 0
    return {
        "part_name": part.name,
        "views": ["top", "front", "right", "isometric"],
        "dimensions": {"width": w, "depth": d, "height": h},
        "dimensions_mm": {"width": w_mm, "depth": d_mm, "height": h_mm},
        "display_unit": unit,
        "has_body": body is not None,
        "unique_edge_count": edge_count,
        "has_scale_bar": True,
        "has_section_view": True,
        "has_isometric": True,
        "has_centerlines": True,
        "has_sheet_border": True,
    }
