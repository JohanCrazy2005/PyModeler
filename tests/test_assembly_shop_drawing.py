"""Tests for assembly shop-drawing views (transformed instances + merged HLR + exploded)."""

import math
from pathlib import Path

from pymodeler.core.mesh import create_cube
from pymodeler.core.part import Part
from pymodeler.core.assembly import Assembly
from pymodeler.core.scene import Transform
from pymodeler.io.shop_drawing import (
    shop_drawing_summary_assembly,
    export_assembly_shop_drawing,
    export_assembly_shop_drawing_dxf,
    _collect_transformed_meshes,
    _merge_meshes,
    _explode_meshes,
)


def _make_cube_part(name: str = "Cube") -> Part:
    part = Part(name=name)
    part._body = create_cube()
    return part


def test_collect_transformed_meshes_basic():
    part = _make_cube_part()
    asm = Assembly(name="TestAsm")
    asm.add_instance(part, transform=Transform(location=[2.0, 0.0, 0.0]), name="A")
    meshes = _collect_transformed_meshes(asm)
    assert len(meshes) == 1
    # All vertices should be shifted by +2 in X
    xs = [v[0] for v in meshes[0].vertices]
    assert min(xs) >= 1.0


def test_merge_meshes():
    part1 = _make_cube_part("P1")
    part2 = _make_cube_part("P2")
    asm = Assembly()
    asm.add_instance(part1, name="I1")
    asm.add_instance(part2, transform=Transform(location=[3.0, 0, 0]), name="I2")
    meshes = _collect_transformed_meshes(asm)
    merged = _merge_meshes(meshes)
    assert merged is not None
    assert len(merged.vertices) == len(part1.body.vertices) + len(part2.body.vertices)
    assert len(merged.faces) == len(part1.body.faces) + len(part2.body.faces)


def test_assembly_summary_two_cubes():
    part = _make_cube_part()
    asm = Assembly(name="TwoCubes")
    asm.add_instance(part, name="Front")
    asm.add_instance(part, transform=Transform(location=[0, 0, -1.5]), name="Back")
    summary = shop_drawing_summary_assembly(asm)
    assert summary["visible_instance_count"] == 2
    assert summary["has_body"] is True
    # Merged cube edges: 24 unique edges total before any culling
    assert summary["iso_edge_count"] == 24
    assert summary["ortho_edge_counts"]["front"] == 24
    # Occlusion should hide some of the rear cube
    assert summary["occlusion_visible_edge_counts"]["front"] < summary["visible_edge_counts"]["front"]
    assert summary.get("explode_factor", 0.0) == 0.0


def test_export_assembly_shop_drawing(tmp_path: Path):
    part = _make_cube_part()
    asm = Assembly(name="ExportAsm")
    asm.add_instance(part, name="Only")
    out = tmp_path / "asm_shop.json"
    data = export_assembly_shop_drawing(asm, str(out))
    assert data["assembly_name"] == "ExportAsm"
    assert len(data["isometric_edges"]) == 12
    assert Path(out).exists()
    assert Path(out).stat().st_size > 100


def test_invisible_instance_skipped():
    part = _make_cube_part()
    asm = Assembly()
    inst = asm.add_instance(part, name="Hidden")
    inst.visible = False
    meshes = _collect_transformed_meshes(asm)
    assert len(meshes) == 0
    summary = shop_drawing_summary_assembly(asm)
    assert summary["visible_instance_count"] == 0
    assert summary["has_body"] is False


def test_explode_meshes_offsets_instances():
    part = _make_cube_part()
    asm = Assembly(name="ExplodeAsm")
    asm.add_instance(part, transform=Transform(location=[0, 0, 0]), name="Center")
    asm.add_instance(part, transform=Transform(location=[2.0, 0, 0]), name="Right")
    meshes = _collect_transformed_meshes(asm)
    exploded = _explode_meshes(meshes, explode_factor=1.5)
    assert len(exploded) == 2
    # Right instance should have moved further in +X
    orig_right_xs = [v[0] for v in meshes[1].vertices]
    exp_right_xs = [v[0] for v in exploded[1].vertices]
    assert max(exp_right_xs) > max(orig_right_xs)
    # Summary should record the factor
    summary = shop_drawing_summary_assembly(asm, explode_factor=1.5)
    assert summary["explode_factor"] == 1.5
    assert summary["has_body"] is True


def test_export_exploded_shop_drawing(tmp_path: Path):
    part = _make_cube_part()
    asm = Assembly(name="ExplodedExport")
    asm.add_instance(part, name="A")
    asm.add_instance(part, transform=Transform(location=[1.0, 0, 0]), name="B")
    out = tmp_path / "exploded.json"
    data = export_assembly_shop_drawing(asm, str(out), explode_factor=2.0)
    assert data["explode_factor"] == 2.0
    assert data["summary"]["explode_factor"] == 2.0
    assert Path(out).exists()


def test_export_assembly_shop_drawing_dxf_per_instance(tmp_path: Path):
    part = _make_cube_part("Cube")
    asm = Assembly(name="DXFAsm")
    asm.add_instance(part, name="Left")
    asm.add_instance(part, transform=Transform(location=[3.0, 0, 0]), name="Right")
    out = tmp_path / "asm_shop.dxf"
    written = export_assembly_shop_drawing_dxf(asm, str(out), explode_factor=1.0, include_per_instance=True)
    assert Path(written).exists()
    assert Path(written).stat().st_size > 200
    # Basic sanity: file is readable by ezdxf
    try:
        import ezdxf
        doc = ezdxf.readfile(str(out))
        layers = [l.dxf.name for l in doc.layers]
        assert any("INST_" in name for name in layers)
        assert "OCCLUSION_VISIBLE_FRONT" in layers
        # Per-instance occlusion layers against the merged scene
        assert any("OCCLUSION_VISIBLE_FRONT" in name and name.startswith("INST_") for name in layers)
        assert any("OCCLUSION_HIDDEN_FRONT" in name and name.startswith("INST_") for name in layers)
        # Per-instance silhouette layers
        assert any("SILHOUETTE_FRONT" in name and name.startswith("INST_") for name in layers)
    except ImportError:
        pass  # ezdxf optional for this smoke test


def test_export_assembly_shop_drawing_dxf_per_instance_dimensions(tmp_path: Path):
    """Per-instance overall dimensions appear on INST_*_DIMENSIONS layers."""
    part = _make_cube_part("Cube")
    asm = Assembly(name="DimAsm")
    asm.add_instance(part, name="Left")
    asm.add_instance(part, transform=Transform(location=[3.0, 0, 0]), name="Right")
    out = tmp_path / "asm_dims.dxf"
    written = export_assembly_shop_drawing_dxf(
        asm, str(out), include_per_instance=True, include_dimensions=True
    )
    assert Path(written).exists()
    try:
        import ezdxf
        doc = ezdxf.readfile(str(out))
        layers = [l.dxf.name for l in doc.layers]
        assert "DIMENSIONS" in layers  # merged overall
        assert "INST_0_DIMENSIONS" in layers
        assert "INST_1_DIMENSIONS" in layers
        msp = doc.modelspace()
        dims = list(msp.query("DIMENSION"))
        # 2 instances * 3 views * 2 dims each = 12, plus 3 views * 2 for merged = 18
        assert len(dims) >= 12
        # Confirm some dimensions live on the per-instance layers
        inst_dims = [d for d in dims if d.dxf.layer.startswith("INST_")]
        assert len(inst_dims) >= 12
    except ImportError:
        pass


def test_export_assembly_shop_drawing_dxf_no_dimensions(tmp_path: Path):
    """include_dimensions=False suppresses DIMENSION entities."""
    part = _make_cube_part("Cube")
    asm = Assembly(name="NoDimAsm")
    asm.add_instance(part, name="Only")
    out = tmp_path / "asm_nodims.dxf"
    written = export_assembly_shop_drawing_dxf(
        asm, str(out), include_per_instance=True, include_dimensions=False
    )
    assert Path(written).exists()
    try:
        import ezdxf
        doc = ezdxf.readfile(str(out))
        dims = list(doc.modelspace().query("DIMENSION"))
        assert len(dims) == 0
    except ImportError:
        pass


def test_export_assembly_shop_drawing_dxf_has_title_block(tmp_path: Path):
    part = _make_cube_part("Cube")
    asm = Assembly(name="TitleAsm")
    asm.add_instance(part, name="A")
    out = tmp_path / "asm_title.dxf"
    written = export_assembly_shop_drawing_dxf(asm, str(out))
    assert Path(written).exists()
    try:
        import ezdxf
        doc = ezdxf.readfile(str(out))
        assert "TITLEBLOCK" in doc.layers
        msp = doc.modelspace()
        texts = list(msp.query("TEXT"))
        text_contents = [t.dxf.text for t in texts if t.dxf.layer == "TITLEBLOCK"]
        assert any("TitleAsm" in t for t in text_contents)
        assert any("PyModeler" in t for t in text_contents)
        polylines = [p for p in msp.query("LWPOLYLINE") if p.dxf.layer == "TITLEBLOCK"]
        assert len(polylines) >= 1
        assert polylines[0].closed
    except ImportError:
        pass
