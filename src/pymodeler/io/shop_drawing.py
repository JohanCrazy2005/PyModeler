"""Shop-drawing stubs: dimensioned orthographic 2D views from a Part.

Generates a simple multi-view DXF (top / front / right) with overall
bounding-box dimensions and a basic title block. Useful manufacturing
hand-off stub until full projected-edge drawings exist.

Uses ezdxf (already a project dependency).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

import ezdxf
from ezdxf.enums import TextEntityAlignment

from pymodeler.core.mesh import Mesh
from pymodeler.core.part import Part


def _mesh_bbox(mesh: Optional[Mesh]) -> tuple[float, float, float]:
    """Return (width_x, depth_y, height_z) of the mesh AABB, or a default box."""
    if mesh is None or not mesh.vertices:
        return 100.0, 60.0, 40.0  # sensible default for empty part
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    zs = [v[2] for v in mesh.vertices]
    return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)


def export_part_shop_drawing(
    part: Part,
    path: str | Path,
    *,
    include_dimensions: bool = True,
    include_title_block: bool = True,
) -> None:
    """Export a simple three-view shop drawing of the part as DXF.

    Layout (X horizontal):
      - Top view  (XY) at x=0
      - Front view (XZ) at x = width + gap
      - Right view (YZ) at x = width + depth + 2*gap

    Overall dimensions are added as linear DIMENSION entities when requested.
    A simple title block is placed below the views when requested.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    body = part.body  # triggers recompute if needed
    w, d, h = _mesh_bbox(body)
    gap = max(w, d, h) * 0.3 + 20.0

    doc = ezdxf.new(setup=True)
    msp = doc.modelspace()

    # Layers
    doc.layers.add("VIEWS", color=7)
    doc.layers.add("DIMENSIONS", color=1)
    doc.layers.add("TEXT", color=3)
    if include_title_block:
        doc.layers.add("TITLEBLOCK", color=5)

    # Title
    msp.add_text(
        f"{part.name} – Shop Drawing (stub)",
        dxfattribs={"layer": "TEXT", "height": 5.0},
    ).set_placement((0, h + gap + 10), align=TextEntityAlignment.LEFT)

    # ----- Top view (XY) -----
    x0, y0 = 0.0, 0.0
    msp.add_lwpolyline(
        [(x0, y0), (x0 + w, y0), (x0 + w, y0 + d), (x0, y0 + d)],
        close=True,
        dxfattribs={"layer": "VIEWS"},
    )
    msp.add_text("TOP", dxfattribs={"layer": "TEXT", "height": 3.0}).set_placement(
        (x0, y0 + d + 5), align=TextEntityAlignment.LEFT
    )

    # ----- Front view (XZ) -----
    x1 = x0 + w + gap
    msp.add_lwpolyline(
        [(x1, y0), (x1 + w, y0), (x1 + w, y0 + h), (x1, y0 + h)],
        close=True,
        dxfattribs={"layer": "VIEWS"},
    )
    msp.add_text("FRONT", dxfattribs={"layer": "TEXT", "height": 3.0}).set_placement(
        (x1, y0 + h + 5), align=TextEntityAlignment.LEFT
    )

    # ----- Right view (YZ) -----
    x2 = x1 + w + gap
    msp.add_lwpolyline(
        [(x2, y0), (x2 + d, y0), (x2 + d, y0 + h), (x2, y0 + h)],
        close=True,
        dxfattribs={"layer": "VIEWS"},
    )
    msp.add_text("RIGHT", dxfattribs={"layer": "TEXT", "height": 3.0}).set_placement(
        (x2, y0 + h + 5), align=TextEntityAlignment.LEFT
    )

    if include_dimensions:
        # Width on top view
        dim = msp.add_linear_dim(
            base=(x0 + w / 2, y0 - 15),
            p1=(x0, y0),
            p2=(x0 + w, y0),
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.render()

        # Depth on top view
        dim = msp.add_linear_dim(
            base=(x0 - 15, y0 + d / 2),
            p1=(x0, y0),
            p2=(x0, y0 + d),
            angle=90,
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.render()

        # Height on front view
        dim = msp.add_linear_dim(
            base=(x1 - 15, y0 + h / 2),
            p1=(x1, y0),
            p2=(x1, y0 + h),
            angle=90,
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.render()

        # Width on front (redundant but clear)
        dim = msp.add_linear_dim(
            base=(x1 + w / 2, y0 - 15),
            p1=(x1, y0),
            p2=(x1 + w, y0),
            dxfattribs={"layer": "DIMENSIONS"},
        )
        dim.render()

    if include_title_block:
        # Place title block below the views (starting at y = -40)
        tb_y = -50.0
        tb_w = x2 + d + 20.0
        tb_h = 35.0
        # Outer rectangle
        msp.add_lwpolyline(
            [
                (0, tb_y),
                (tb_w, tb_y),
                (tb_w, tb_y - tb_h),
                (0, tb_y - tb_h),
            ],
            close=True,
            dxfattribs={"layer": "TITLEBLOCK"},
        )
        # Vertical dividers
        msp.add_line((tb_w * 0.55, tb_y), (tb_w * 0.55, tb_y - tb_h), dxfattribs={"layer": "TITLEBLOCK"})
        msp.add_line((tb_w * 0.75, tb_y), (tb_w * 0.75, tb_y - tb_h), dxfattribs={"layer": "TITLEBLOCK"})

        # Labels and values
        msp.add_text("PART:", dxfattribs={"layer": "TITLEBLOCK", "height": 2.5}).set_placement(
            (5, tb_y - 8), align=TextEntityAlignment.LEFT
        )
        msp.add_text(part.name, dxfattribs={"layer": "TITLEBLOCK", "height": 3.0}).set_placement(
            (40, tb_y - 8), align=TextEntityAlignment.LEFT
        )
        msp.add_text("DATE:", dxfattribs={"layer": "TITLEBLOCK", "height": 2.5}).set_placement(
            (5, tb_y - 18), align=TextEntityAlignment.LEFT
        )
        msp.add_text(datetime.now().strftime("%Y-%m-%d"), dxfattribs={"layer": "TITLEBLOCK", "height": 3.0}).set_placement(
            (40, tb_y - 18), align=TextEntityAlignment.LEFT
        )
        msp.add_text("SCALE:", dxfattribs={"layer": "TITLEBLOCK", "height": 2.5}).set_placement(
            (tb_w * 0.55 + 5, tb_y - 8), align=TextEntityAlignment.LEFT
        )
        msp.add_text("1:1", dxfattribs={"layer": "TITLEBLOCK", "height": 3.0}).set_placement(
            (tb_w * 0.55 + 40, tb_y - 8), align=TextEntityAlignment.LEFT
        )
        msp.add_text("DRAWN:", dxfattribs={"layer": "TITLEBLOCK", "height": 2.5}).set_placement(
            (tb_w * 0.55 + 5, tb_y - 18), align=TextEntityAlignment.LEFT
        )
        msp.add_text("PyModeler", dxfattribs={"layer": "TITLEBLOCK", "height": 3.0}).set_placement(
            (tb_w * 0.55 + 40, tb_y - 18), align=TextEntityAlignment.LEFT
        )
        msp.add_text("UNITS: mm", dxfattribs={"layer": "TITLEBLOCK", "height": 2.5}).set_placement(
            (tb_w * 0.75 + 5, tb_y - 12), align=TextEntityAlignment.LEFT
        )

    doc.saveas(path)


def shop_drawing_summary(part: Part) -> dict:
    """Return a dict describing the generated views (for tests / UI)."""
    body = part.body
    w, d, h = _mesh_bbox(body)
    return {
        "part_name": part.name,
        "views": ["top", "front", "right"],
        "dimensions": {"width": w, "depth": d, "height": h},
        "has_body": body is not None,
        "has_title_block": True,
    }
