"""Shop-drawing tests."""
from pathlib import Path

import pytest

from pymodeler.core.mesh import create_cube
from pymodeler.core.part import Part
from pymodeler.io.shop_drawing import (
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
