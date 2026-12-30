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


def test_export_part_shop_drawing_dxf_title_block_size_and_position(tmp_path: Path):
    part = Part(name="SizedTitle")
    part._body = create_cube()
    out = tmp_path / "sized_title.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        title_width=120.0,
        title_height=50.0,
        title_x=10.0,
        title_y=20.0,
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    msp = doc.modelspace()
    polys = [p for p in msp.query("LWPOLYLINE") if p.dxf.layer == "TITLEBLOCK"]
    assert len(polys) == 1
    poly = polys[0]
    assert poly.closed
    pts = list(poly.get_points())
    # Bottom-left should be at (10, 20); top-right at (130, 70)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    assert min(xs) == pytest.approx(10.0)
    assert max(xs) == pytest.approx(130.0)
    assert min(ys) == pytest.approx(20.0)
    assert max(ys) == pytest.approx(70.0)
    # Text should still appear
    texts = [t.dxf.text for t in msp.query("TEXT") if t.dxf.layer == "TITLEBLOCK"]
    assert any("SizedTitle" in t for t in texts)


def test_export_part_shop_drawing_dxf_optional_logo(tmp_path: Path):
    """Optional simple vector logo (circle + cross) appears inside the title block."""
    part = Part(name="LogoPart")
    part._body = create_cube()
    out = tmp_path / "logo.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        include_logo=True,
        title_width=100.0,
        title_height=50.0,
        title_x=10.0,
        title_y=10.0,
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    msp = doc.modelspace()
    circles = list(msp.query("CIRCLE"))
    assert len(circles) == 1
    assert circles[0].dxf.layer == "TITLEBLOCK"
    lines = list(msp.query("LINE"))
    logo_lines = [ln for ln in lines if ln.dxf.layer == "TITLEBLOCK"]
    assert len(logo_lines) >= 2
    # Title block polyline still present and correctly sized
    polys = [p for p in msp.query("LWPOLYLINE") if p.dxf.layer == "TITLEBLOCK"]
    assert len(polys) == 1
    pts = list(polys[0].get_points())
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    assert min(xs) == pytest.approx(10.0)
    assert max(xs) == pytest.approx(110.0)
    assert min(ys) == pytest.approx(10.0)
    assert max(ys) == pytest.approx(60.0)


def test_export_part_shop_drawing_dxf_optional_image_logo(tmp_path: Path):
    """Optional raster image logo is attached when a valid image path is supplied."""
    # Create a tiny dummy PNG for the test
    from PIL import Image
    img_path = tmp_path / "logo.png"
    Image.new("RGB", (32, 16), color="red").save(img_path)

    part = Part(name="ImageLogoPart")
    part._body = create_cube()
    out = tmp_path / "image_logo.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        logo_image_path=str(img_path),
        title_width=100.0,
        title_height=50.0,
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    # Image definition should exist
    assert any(img.dxf.filename.endswith("logo.png") for img in doc.objects.query("IMAGEDEF"))


def test_slice_cube_midplane_closed_square():
    """Mid-plane slice of unit cube yields one closed square polyline."""
    cube = create_cube()
    segs = slice_mesh_with_plane(cube, (0, 0, 0), (0, 0, 1))
    polys = chain_section_segments(segs)
    assert len(polys) == 1
    poly = polys[0]
    assert len(poly) >= 4
    # Closed
    assert np.allclose(poly[0], poly[-1])
    # All points have z == 0 and form a square of side 2
    zs = [p[2] for p in poly]
    assert all(abs(z) < 1e-8 for z in zs)
    xs = sorted(set(round(p[0], 6) for p in poly))
    ys = sorted(set(round(p[1], 6) for p in poly))
    assert xs == [-1.0, 1.0]
    assert ys == [-1.0, 1.0]


def test_export_part_shop_drawing_dxf_with_section(tmp_path: Path):
    """Section plane produces a SECTION layer with a closed polyline."""
    part = Part(name="SectionPart")
    part._body = create_cube()
    out = tmp_path / "section.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        section_origin=(0, 0, 0),
        section_normal=(0, 0, 1),
        section_view="top",
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    assert "SECTION" in doc.layers
    msp = doc.modelspace()
    polys = [p for p in msp.query("LWPOLYLINE") if p.dxf.layer == "SECTION"]
    assert len(polys) == 1
    assert polys[0].closed


def test_export_part_shop_drawing_dxf_section_hatch(tmp_path: Path):
    """Closed section loops receive an optional hatch on SECTION_HATCH layer."""
    part = Part(name="HatchSectionPart")
    part._body = create_cube()
    out = tmp_path / "section_hatch.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        section_origin=(0, 0, 0),
        section_normal=(0, 0, 1),
        section_view="top",
        hatch_section=True,
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    assert "SECTION_HATCH" in doc.layers
    msp = doc.modelspace()
    hatches = list(msp.query("HATCH"))
    assert len(hatches) >= 1
    assert any(h.dxf.layer == "SECTION_HATCH" for h in hatches)
    # Section polyline still present
    polys = [p for p in msp.query("LWPOLYLINE") if p.dxf.layer == "SECTION"]
    assert len(polys) == 1
    assert polys[0].closed


def test_export_part_shop_drawing_dxf_section_no_hatch(tmp_path: Path):
    """hatch_section=False omits the hatch layer and entities."""
    part = Part(name="NoHatchSection")
    part._body = create_cube()
    out = tmp_path / "section_no_hatch.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        section_origin=(0, 0, 0),
        section_normal=(0, 0, 1),
        hatch_section=False,
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    assert "SECTION_HATCH" not in doc.layers
    msp = doc.modelspace()
    hatches = list(msp.query("HATCH"))
    assert len(hatches) == 0
    # Polyline still there
    polys = [p for p in msp.query("LWPOLYLINE") if p.dxf.layer == "SECTION"]
    assert len(polys) == 1


def test_silhouette_and_simple_hlr_on_cube():
    """Unit cube: silhouette is the outer square (4 edges); front-facing edges match silhouette."""
    cube = create_cube()
    sil = get_silhouette_edges(cube, "front")
    assert len(sil) == 4
    vis = get_visible_edges(cube, "front")
    assert len(vis) == 4
    hid = get_hidden_edges(cube, "front")
    assert len(hid) == 8
    # All silhouette edges are among the visible edges
    assert set(sil) <= set(vis)
    # Top and right views also yield square silhouettes
    assert len(get_silhouette_edges(cube, "top")) == 4
    assert len(get_silhouette_edges(cube, "right")) == 4
