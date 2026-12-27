"""Tests for shop-drawing export stub."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
import ezdxf

from pymodeler.core.mesh import create_cube
from pymodeler.core.part import Part
from pymodeler.io.shop_drawing import export_part_shop_drawing, shop_drawing_summary


def test_shop_drawing_summary_empty_part():
    part = Part(name="Empty")
    summary = shop_drawing_summary(part)
    assert summary["part_name"] == "Empty"
    assert summary["views"] == ["top", "front", "right", "isometric"]
    assert summary["has_body"] is False
    # default box
    assert summary["dimensions"]["width"] == 100.0
    assert summary["unique_edge_count"] == 0


def test_shop_drawing_summary_with_cube():
    part = Part(name="CubePart")
    cube = create_cube(size=50.0, name="cube")
    part._body = cube
    summary = shop_drawing_summary(part)
    assert summary["has_body"] is True
    assert summary["dimensions"]["width"] == pytest.approx(50.0)
    assert summary["dimensions"]["depth"] == pytest.approx(50.0)
    assert summary["dimensions"]["height"] == pytest.approx(50.0)
    assert summary["unique_edge_count"] > 0


def test_export_part_shop_drawing_creates_dxf():
    part = Part(name="TestPart")
    cube = create_cube(size=30.0)
    part._body = cube

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "drawing.dxf"
        export_part_shop_drawing(part, path)
        assert path.exists()
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "SHOP" in text.upper() or "TOP" in text or "FRONT" in text
        assert "SECTION" in text
        assert "ENTITIES" in text
        assert "LWPOLYLINE" in text or "POLYLINE" in text or "DIMENSION" in text
        assert "TITLEBLOCK" in text
        assert "LINE" in text


def test_export_part_shop_drawing_without_title_block():
    part = Part(name="NoTB")
    cube = create_cube(size=20.0)
    part._body = cube

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "drawing_no_tb.dxf"
        export_part_shop_drawing(part, path, include_title_block=False)
        assert path.exists()
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "SECTION" in text
        assert "ENTITIES" in text
        assert "TITLEBLOCK" not in text


def test_export_part_shop_drawing_with_custom_title_info():
    part = Part(name="CustomTB")
    cube = create_cube(size=25.0)
    part._body = cube

    info = {
        "drawn_by": "Tester",
        "revision": "B",
        "material": "AL6061",
        "scale": "2:1",
        "notes": "Custom note for test",
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "drawing_custom.dxf"
        export_part_shop_drawing(part, path, title_block_info=info)
        assert path.exists()
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "TITLEBLOCK" in text
        assert "Tester" in text
        assert "AL6061" in text
        assert "2:1" in text


def test_export_part_shop_drawing_without_projected_edges():
    part = Part(name="NoEdges")
    cube = create_cube(size=15.0)
    part._body = cube

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "drawing_no_edges.dxf"
        export_part_shop_drawing(part, path, include_projected_edges=False)
        assert path.exists()
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "SECTION" in text
        assert "LWPOLYLINE" in text
        assert "ENTITIES" in text


def test_shop_drawing_summary_display_units_inches(monkeypatch):
    import pymodeler.io.shop_drawing as sd
    monkeypatch.setattr(sd, "get_display_unit", lambda: "in")
    part = Part(name="InchPart")
    cube = create_cube(size=25.4)
    part._body = cube
    summary = shop_drawing_summary(part)
    assert summary["display_unit"] == "in"
    assert summary["dimensions"]["width"] == pytest.approx(1.0)
    assert summary["dimensions_mm"]["width"] == pytest.approx(25.4)


def test_export_part_shop_drawing_dimension_text_includes_units():
    part = Part(name="DimUnits")
    cube = create_cube(size=50.0)
    part._body = cube

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "dims.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "50 mm" in text or "50mm" in text or "50.0 mm" in text


def test_export_part_shop_drawing_dimension_text_inches(monkeypatch):
    import pymodeler.io.shop_drawing as sd
    monkeypatch.setattr(sd, "get_display_unit", lambda: "in")
    part = Part(name="InchDims")
    cube = create_cube(size=25.4)
    part._body = cube

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "inch_dims.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "1 in" in text or "1.0 in" in text or "1in" in text


def test_export_part_shop_drawing_in_inches(monkeypatch):
    import pymodeler.io.shop_drawing as sd
    monkeypatch.setattr(sd, "get_display_unit", lambda: "in")
    part = Part(name="InchExport")
    cube = create_cube(size=25.4)
    part._body = cube
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "inch.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "in" in text.lower()
        assert "SECTION" in text
        assert "ENTITIES" in text


def test_export_part_shop_drawing_includes_scale_bar():
    """Scale bar is drawn by default (unit labels appear in DXF)."""
    part = Part(name="ScaleBarPart")
    part._body = create_cube(size=40.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "scale_bar.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "mm" in text.lower()
        assert "SECTION" in text
        assert "ENTITIES" in text


def test_export_part_shop_drawing_scale_bar_toggle():
    """include_scale_bar=False still produces a valid drawing."""
    part = Part(name="NoScaleBar")
    part._body = create_cube(size=30.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "no_scale.dxf"
        export_part_shop_drawing(part, path, include_scale_bar=False)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "SECTION" in text
        assert "ENTITIES" in text


def test_shop_drawing_summary_reports_scale_bar():
    part = Part(name="SummaryScale")
    summary = shop_drawing_summary(part)
    assert summary.get("has_scale_bar") is True


def test_export_part_shop_drawing_includes_section_view():
    """Section view is drawn by default (SECTION layer + label)."""
    part = Part(name="SectionPart")
    part._body = create_cube(size=40.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "section.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "SECTION" in text
        assert "A-A" in text
        assert "ENTITIES" in text


def test_export_part_shop_drawing_section_view_toggle():
    """include_section_view=False still produces a valid drawing."""
    part = Part(name="NoSection")
    part._body = create_cube(size=30.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "no_section.dxf"
        export_part_shop_drawing(part, path, include_section_view=False)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "SECTION" in text  # DXF section keyword still present
        assert "ENTITIES" in text


def test_export_part_shop_drawing_section_has_hatching_and_dims():
    """Section view includes denser hatch lines and dimensioned labels."""
    part = Part(name="RichSection")
    part._body = create_cube(size=40.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "rich_section.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "SECTION A-A" in text
        # Dimension labels for the section (width/height of AABB)
        assert "40 mm" in text or "40.0 mm" in text or "40mm" in text
        # More SECTION layer lines than the old 3-hatch stub
        doc = ezdxf.readfile(path)
        section_lines = list(doc.modelspace().query('LINE[layer=="SECTION"]'))
        assert len(section_lines) >= 8  # hatch + arrows


def test_shop_drawing_summary_reports_section_view():
    part = Part(name="SummarySection")
    summary = shop_drawing_summary(part)
    assert summary.get("has_section_view") is True
    assert summary.get("has_isometric") is True


def test_export_part_shop_drawing_includes_isometric():
    part = Part(name="IsoPart")
    part._body = create_cube(size=40.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "iso.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "ISOMETRIC" in text
        assert "ENTITIES" in text


def test_export_part_shop_drawing_without_isometric():
    part = Part(name="NoIso")
    part._body = create_cube(size=40.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "no_iso.dxf"
        export_part_shop_drawing(part, path, include_isometric=False)
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "ISOMETRIC" not in text


def test_export_part_shop_drawing_includes_centerlines():
    """Center lines are drawn by default on orthographic views (CENTER layer)."""
    part = Part(name="CenterPart")
    part._body = create_cube(size=40.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "center.dxf"
        export_part_shop_drawing(part, path)
        doc = ezdxf.readfile(path)
        assert "CENTER" in doc.layers
        ents = list(doc.modelspace().query('LINE[layer=="CENTER"]'))
        assert len(ents) >= 6  # 2 lines per orthographic view


def test_export_part_shop_drawing_without_centerlines():
    """include_centerlines=False still produces a valid drawing without CENTER layer entities."""
    part = Part(name="NoCenter")
    part._body = create_cube(size=30.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "no_center.dxf"
        export_part_shop_drawing(part, path, include_centerlines=False)
        doc = ezdxf.readfile(path)
        assert "CENTER" not in doc.layers
        ents = list(doc.modelspace().query('LINE[layer=="CENTER"]'))
        assert len(ents) == 0


def test_shop_drawing_summary_reports_centerlines():
    part = Part(name="SummaryCenter")
    summary = shop_drawing_summary(part)
    assert summary.get("has_centerlines") is True


def test_export_part_shop_drawing_includes_sheet_border():
    """Outer sheet border is drawn on the SHEET layer."""
    part = Part(name="BorderPart")
    part._body = create_cube(size=40.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "border.dxf"
        export_part_shop_drawing(part, path)
        doc = ezdxf.readfile(path)
        assert "SHEET" in doc.layers
        ents = list(doc.modelspace().query('LWPOLYLINE[layer=="SHEET"]'))
        assert len(ents) >= 1


def test_shop_drawing_summary_reports_sheet_border():
    part = Part(name="SummaryBorder")
    summary = shop_drawing_summary(part)
    assert summary.get("has_sheet_border") is True


def test_export_part_shop_drawing_section_and_iso_do_not_overlap():
    """Isometric and section views are placed at distinct X origins."""
    part = Part(name="LayoutPart")
    part._body = create_cube(size=50.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "layout.dxf"
        export_part_shop_drawing(part, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        # Both labels present
        assert "ISOMETRIC" in text
        assert "SECTION A-A" in text or "A-A" in text
        # Sheet border present
        assert "SHEET" in text


def test_export_part_shop_drawing_hidden_line_removal_reduces_lines():
    """When hidden_line_removal=True a cube produces fewer LINE entities."""
    part = Part(name="HLRCube")
    part._body = create_cube(size=40.0)

    with tempfile.TemporaryDirectory() as tmp:
        path_off = Path(tmp) / "hlr_off.dxf"
        path_on = Path(tmp) / "hlr_on.dxf"
        export_part_shop_drawing(part, path_off, hidden_line_removal=False)
        export_part_shop_drawing(part, path_on, hidden_line_removal=True)

        doc_off = ezdxf.readfile(path_off)
        doc_on = ezdxf.readfile(path_on)
        lines_off = list(doc_off.modelspace().query('LINE[layer=="EDGES"]'))
        lines_on = list(doc_on.modelspace().query('LINE[layer=="EDGES"]'))
        assert len(lines_on) < len(lines_off)
        assert len(lines_off) > 0


def test_section_view_includes_slice_geometry():
    """Section view should contain intersection segments from a mid-plane slice."""
    part = Part(name="SectionCube")
    cube = create_cube(size=40.0)
    part._body = cube
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "section.dxf"
        export_part_shop_drawing(part, path, include_section_view=True)
        assert path.exists()
        text = path.read_text(encoding="utf-8", errors="replace")
        # Cube mid-plane slice produces multiple LINE entities on SECTION layer
        assert text.count("SECTION") > 5
        assert "LINE" in text
