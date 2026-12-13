"""Tests for shop-drawing export stub."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from pymodeler.core.mesh import create_cube
from pymodeler.core.part import Part
from pymodeler.io.shop_drawing import export_part_shop_drawing, shop_drawing_summary


def test_shop_drawing_summary_empty_part():
    part = Part(name="Empty")
    summary = shop_drawing_summary(part)
    assert summary["part_name"] == "Empty"
    assert summary["views"] == ["top", "front", "right"]
    assert summary["has_body"] is False
    # default box
    assert summary["dimensions"]["width"] == 100.0


def test_shop_drawing_summary_with_cube():
    part = Part(name="CubePart")
    # Force a body by attaching a dummy mesh via recompute path is hard;
    # just set the cached body for the test.
    cube = create_cube(size=50.0, name="cube")
    part._body = cube
    summary = shop_drawing_summary(part)
    assert summary["has_body"] is True
    assert summary["dimensions"]["width"] == pytest.approx(50.0)
    assert summary["dimensions"]["depth"] == pytest.approx(50.0)
    assert summary["dimensions"]["height"] == pytest.approx(50.0)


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
        # Basic DXF structure
        assert "SECTION" in text
        assert "ENTITIES" in text
        # Dimension or view entities present
        assert "LWPOLYLINE" in text or "POLYLINE" in text or "DIMENSION" in text
        # Default includes title block
        assert "TITLEBLOCK" in text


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
        # Layer name must not appear when title block is disabled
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
