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
    project_section_segments,
    chain_section_segments,
    project_section_polylines,
    get_projected_aabb,
    get_overall_dimensions,
    shop_drawing_summary,
    export_part_shop_drawing_dxf,
)


def test_iso_project_basic():
    # Simple sanity
    p = _iso_project([1.0, 0.0, 0.0])
    assert len(p) == 2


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


def test_export_part_shop_drawing_dxf_title_block_customization(tmp_path: Path):
    part = Part(name="CustomTitle")
    part._body = create_cube()
    out = tmp_path / "custom_title.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        scale="1:2",
        units="in",
        extra_fields={"Revision": "A", "Material": "Al6061", "Drawn by": "PyModeler"},
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    msp = doc.modelspace()
    texts = [t.dxf.text for t in msp.query("TEXT") if t.dxf.layer == "TITLEBLOCK"]
    joined = " | ".join(texts)
    assert "CustomTitle" in joined
    assert "1:2" in joined
    assert "in" in joined
    assert "Revision: A" in joined
    assert "Material: Al6061" in joined
    assert "Drawn by: PyModeler" in joined
