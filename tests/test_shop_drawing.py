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
    shop_drawing_summary,
    export_part_shop_drawing,
    export_part_shop_drawing_dxf,
    get_projected_aabb,
    get_overall_dimensions,
)


def test_iso_project_basic():
    # Origin stays near origin
    x, y = _iso_project((0, 0, 0))
    assert abs(x) < 1e-8
    assert abs(y) < 1e-8


def test_ortho_project_views():
    p = (1.0, 2.0, 3.0)
    assert _ortho_project(p, "front") == (1.0, 2.0)
    assert _ortho_project(p, "top") == (1.0, 3.0)
    assert _ortho_project(p, "right") == (2.0, 3.0)


def test_cube_iso_edges_count():
    cube = create_cube()
    lines = _project_iso_edges(cube)
    assert len(lines) == 12  # cube has 12 unique edges
    # All lines are finite
    for p1, p2 in lines:
        assert all(math.isfinite(c) for c in p1 + p2)


def test_cube_ortho_edges_count():
    cube = create_cube()
    for view in ("front", "top", "right"):
        lines = _project_ortho_edges(cube, view)
        assert len(lines) == 12
        for p1, p2 in lines:
            assert all(math.isfinite(c) for c in p1 + p2)


def test_cube_silhouette_edges():
    cube = create_cube()
    for view in ("front", "top", "right"):
        sil = get_silhouette_edges(cube, view)
        # A cube should have 4 silhouette edges per orthographic view (the outer rectangle)
        assert len(sil) == 4
        proj = _project_silhouette_edges(cube, view)
        assert len(proj) == 4
        for p1, p2 in proj:
            assert all(math.isfinite(c) for c in p1 + p2)


def test_cube_visible_hidden_edges():
    cube = create_cube()
    for view in ("front", "top", "right"):
        vis = get_visible_edges(cube, view)
        hid = get_hidden_edges(cube, view)
        # Cube has 12 unique edges; one front face contributes 4 visible edges
        assert len(vis) == 4
        assert len(hid) == 8
        # No overlap
        assert set(vis).isdisjoint(set(hid))
        # All edges accounted for
        assert len(set(vis) | set(hid)) == 12


def test_slice_cube_midplane():
    cube = create_cube()  # typically spans [-0.5, 0.5] or [0,1]
    segs = slice_mesh_with_plane(cube)
    # A mid-plane cut of a cube should produce a closed quadrilateral (4 segments)
    assert len(segs) >= 3
    # Segments are 3D points
    for a, b in segs:
        assert len(a) == 3 and len(b) == 3


def test_project_section_segments():
    cube = create_cube()
    segs = slice_mesh_with_plane(cube)
    proj = project_section_segments(segs, "front")
    assert len(proj) == len(segs)
    for p1, p2 in proj:
        assert len(p1) == 2 and len(p2) == 2


def test_chain_section_segments_cube():
    cube = create_cube()
    segs = slice_mesh_with_plane(cube)
    polys = chain_section_segments(segs)
    # Mid-plane cut of a cube should chain into a single closed quadrilateral
    assert len(polys) == 1
    assert len(polys[0]) == 4  # closed loop without duplicated point
    # Projected polyline is also 4 points
    proj = project_section_polylines(polys, "front")
    assert len(proj) == 1
    assert len(proj[0]) == 4


def test_shop_drawing_summary_with_part():
    part = Part(name="TestCube")
    # Minimal history that produces a cube body via a sketch-less path is hard;
    # just attach a prebuilt mesh by faking recompute result for the test.
    cube = create_cube()
    part._body = cube  # bypass recompute for unit test
    summary = shop_drawing_summary(part)
    assert summary["has_body"] is True
    assert summary["iso_edge_count"] == 12
    assert summary["ortho_edge_counts"]["front"] == 12
    assert summary["silhouette_edge_counts"]["front"] == 4
    assert summary["visible_edge_counts"]["front"] == 4
    assert summary["hidden_edge_counts"]["front"] == 8
    assert summary["section_segment_count"] >= 3
    assert summary["section_polyline_count"] >= 1
    assert "kernel" in summary["notes"].lower() or "mesh" in summary["notes"].lower()


def test_export_part_shop_drawing():
    part = Part(name="ExportTest")
    part._body = create_cube()
    data = export_part_shop_drawing(part)
    assert data["part_name"] == "ExportTest"
    assert len(data["isometric_edges"]) == 12
    assert len(data["orthographic"]["front"]) == 12
    assert len(data["silhouettes"]["front"]) == 4
    assert len(data["visible"]["front"]) == 4
    assert len(data["hidden"]["front"]) == 8
    assert len(data["section_segments"]) >= 3
    assert "section_polylines" in data
    assert len(data["section_polylines"]) >= 1
    assert "section_projected" in data
    assert "section_polylines_projected" in data
    assert "summary" in data


def test_export_part_shop_drawing_dxf(tmp_path: Path):
    part = Part(name="DXFTest")
    part._body = create_cube()
    out = tmp_path / "shop.dxf"
    written = export_part_shop_drawing_dxf(part, str(out))
    assert Path(written).exists()
    assert Path(written).stat().st_size > 100  # non-empty DXF


def test_occlusion_aware_cube_matches_simple():
    cube = create_cube()
    for view in ("front", "top", "right"):
        simple = get_visible_edges(cube, view)
        occ = get_occlusion_aware_visible_edges(cube, view)
        assert set(simple) == set(occ)
        assert len(get_occlusion_aware_hidden_edges(cube, view)) == len(get_hidden_edges(cube, view))


def test_occlusion_aware_hides_back_cube():
    # Two unit cubes: front at origin, back translated in -Z so it is fully behind and overlaps in projection
    front = create_cube()
    back = create_cube()
    verts = [ (v[0], v[1], v[2] - 1.5) for v in back.vertices ]
    back = Mesh(vertices=verts, faces=back.faces)
    n = len(front.vertices)
    all_v = front.vertices + back.vertices
    all_f = front.faces + [[i + n for i in f] for f in back.faces]
    combined = Mesh(vertices=all_v, faces=all_f)
    simple = set(get_visible_edges(combined, "front"))
    occ = set(get_occlusion_aware_visible_edges(combined, "front"))
    # Simple marks both front faces visible (8 edges); occlusion keeps only the nearer 4
    assert len(simple) == 8
    assert len(occ) == 4
    assert occ.issubset(simple)
    assert len(simple - occ) == 4


def test_get_overall_dimensions_cube():
    cube = create_cube()
    # Unit cube typically spans 1.0 in each axis
    for view in ("front", "top", "right"):
        w, h = get_overall_dimensions(cube, view)
        assert abs(w - 2.0) < 1e-6
        assert abs(h - 2.0) < 1e-6
        aabb = get_projected_aabb(cube, view)
        assert len(aabb) == 2


def test_export_part_shop_drawing_dxf_with_dimensions(tmp_path: Path):
    part = Part(name="DimCube")
    part._body = create_cube()
    out = tmp_path / "shop_dims.dxf"
    written = export_part_shop_drawing_dxf(part, str(out), include_dimensions=True)
    assert Path(written).exists()
    import ezdxf
    doc = ezdxf.readfile(written)
    assert "DIMENSIONS" in doc.layers
    dims = list(doc.modelspace().query("DIMENSION"))
    # Three views × two overall dims each = at least 6
    assert len(dims) >= 6


def test_export_part_shop_drawing_dxf_without_dimensions(tmp_path: Path):
    part = Part(name="NoDimCube")
    part._body = create_cube()
    out = tmp_path / "shop_nodims.dxf"
    written = export_part_shop_drawing_dxf(part, str(out), include_dimensions=False)
    import ezdxf
    doc = ezdxf.readfile(written)
    dims = list(doc.modelspace().query("DIMENSION"))
    assert len(dims) == 0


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
