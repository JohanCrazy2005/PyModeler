import pytest
"""Tests for shop-drawing isometric/orthographic projection, silhouettes, section slices, and DXF export."""

import math
from pathlib import Path

from pymodeler.core.mesh import create_cube, Mesh
from pymodeler.core.part import Part
from pymodeler.io.shop_drawing import (
    _iso_project,
    _ortho_project,
    _project_iso_edges,
    _project_ortho_edges,
    get_silhouette_edges,
    _project_silhouette_edges,
    get_visible_edges,
    get_hidden_edges,
    get_occlusion_aware_visible_edges,
    get_occlusion_aware_hidden_edges,
    slice_mesh_with_plane,
    chain_section_segments,
    project_section_segments,
    project_section_polylines,
    get_projected_aabb,
    get_overall_dimensions,
    export_part_shop_drawing,
    export_part_shop_drawing_dxf,
    shop_drawing_summary,
)


def test_export_part_shop_drawing_dxf_has_title_block(tmp_path: Path):
    part = Part(name="TitleTestPart")
    part._body = create_cube()
    out = tmp_path / "title.dxf"
    written = export_part_shop_drawing_dxf(part, str(out))
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    assert "TITLEBLOCK" in doc.layers
    msp = doc.modelspace()
    texts = list(msp.query("TEXT"))
    text_contents = [t.dxf.text for t in texts if t.dxf.layer == "TITLEBLOCK"]
    assert any("TitleTestPart" in t for t in text_contents)
    assert any("PyModeler" in t for t in text_contents)
    polylines = list(msp.query("LWPOLYLINE"))
    title_polys = [p for p in polylines if p.dxf.layer == "TITLEBLOCK"]
    assert len(title_polys) >= 1
    # Closed
    assert title_polys[0].closed


def test_section_area_on_cube():
    """Section through the middle of a unit cube yields a square of area 4."""
    from pymodeler.io.shop_drawing import compute_section_areas
    m = create_cube()  # vertices from -1 to 1, so side length 2, area 4
    segs = slice_mesh_with_plane(m, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    polys = chain_section_segments(segs)
    assert len(polys) == 1
    areas = compute_section_areas(polys, view="top")
    assert len(areas) == 1
    assert abs(areas[0] - 4.0) < 1e-4


def test_section_area_annotation_in_dxf(tmp_path: Path):
    part = Part(name="SectionAreaPart")
    part._body = create_cube()
    out = tmp_path / "section_area.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        section_origin=(0.0, 0.0, 0.0),
        section_normal=(0.0, 0.0, 1.0),
        section_view="top",
        hatch_section=False,
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    msp = doc.modelspace()
    texts = [t.dxf.text for t in msp.query("TEXT") if t.dxf.layer == "SECTION"]
    assert any(t.startswith("A=") for t in texts)
