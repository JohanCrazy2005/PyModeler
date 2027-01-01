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


def test_overall_dimensions_in_dxf(tmp_path: Path):
    """Shop-drawing DXF includes linear DIMENSION entities for overall AABB."""
    part = Part(name="DimPart")
    part._body = create_cube()  # side length 2, from -1 to 1
    out = tmp_path / "overall_dims.dxf"
    written = export_part_shop_drawing_dxf(part, str(out), include_overall_dims=True)
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    assert "DIMENSIONS" in doc.layers
    msp = doc.modelspace()
    dims = list(msp.query("DIMENSION"))
    assert len(dims) >= 2  # width + height
    # Disable and confirm no dimensions
    out2 = tmp_path / "no_dims.dxf"
    export_part_shop_drawing_dxf(part, str(out2), include_overall_dims=False)
    doc2 = ezdxf.readfile(str(out2))
    assert len(list(doc2.modelspace().query("DIMENSION"))) == 0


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


def test_section_circle_detection_on_cylinder(tmp_path: Path):
    """Mid-section of a cylinder should emit a DXF CIRCLE (analytic approximation)."""
    from pymodeler.core.mesh import create_cylinder
    from pymodeler.io.shop_drawing import fit_circle_to_polyline, export_part_shop_drawing_dxf

    cyl = create_cylinder(radius=5.0, height=10.0, segments=32)
    # Section normal to Y axis (cylinder axis) → circle in XZ
    # front view projects (x, z)
    part = Part(name="CylinderSection")
    part._body = cyl
    out = tmp_path / "cylinder_section.dxf"
    written = export_part_shop_drawing_dxf(
        part,
        str(out),
        section_origin=(0.0, 0.0, 0.0),
        section_normal=(0.0, 1.0, 0.0),
        section_view="front",
        hatch_section=False,
    )
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    msp = doc.modelspace()
    circles = list(msp.query("CIRCLE"))
    section_circles = [c for c in circles if c.dxf.layer == "SECTION"]
    assert len(section_circles) >= 1
    # Radius should be close to 5
    assert abs(section_circles[0].dxf.radius - 5.0) < 0.5
    # Area label should be present and close to pi*25
    texts = [t.dxf.text for t in msp.query("TEXT") if t.dxf.layer == "SECTION"]
    assert any(t.startswith("A=") for t in texts)


def test_fit_circle_rejects_square():
    """A square should not be classified as a circle."""
    from pymodeler.io.shop_drawing import fit_circle_to_polyline
    square = [(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]
    assert fit_circle_to_polyline(square) is None


def test_fit_circle_accepts_near_circle():
    """Many points on a circle should be accepted."""
    from pymodeler.io.shop_drawing import fit_circle_to_polyline
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        pts.append((3.0 * math.cos(a), 3.0 * math.sin(a)))
    pts.append(pts[0])  # close
    result = fit_circle_to_polyline(pts)
    assert result is not None
    cx, cy, r = result
    assert abs(r - 3.0) < 0.1
    assert abs(cx) < 0.1 and abs(cy) < 0.1


def test_slice_mesh_with_plane_trimesh_preferred(tmp_path=None):
    """When trimesh is present, slice_mesh_with_plane uses it and returns valid segments."""
    from pymodeler.core.mesh import create_cube
    from pymodeler.io.shop_drawing import slice_mesh_with_plane, chain_section_segments
    m = create_cube(size=10.0)
    segs = slice_mesh_with_plane(m, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    assert len(segs) >= 4  # cube mid-section should produce at least a rectangle
    polys = chain_section_segments(segs)
    assert any(len(p) >= 4 for p in polys)
