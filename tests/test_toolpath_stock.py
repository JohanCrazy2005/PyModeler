"""Tests for stock-driven toolpath creation and facing strategy."""

import pytest

from pymodeler.core import (
    ExtrudeFeature,
    FeatureHistory,
    Part,
    ToolpathJob,
    ToolpathValidationError,
    create_rectangle_sketch,
    create_toolpath_from_part,
)
from pymodeler.core.material import MaterialStore


def test_facing_strategy_generate():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=2,
        tool_diameter=6,
        strategy="facing",
        stepover_fraction=0.5,
        depth_of_cut=1.0,
    )
    job.generate()
    assert job.gcode
    assert "G01" in job.gcode
    assert "M30" in job.gcode
    assert job.estimated_length > 0
    # Facing should cover beyond the nominal rectangle (overshoot)
    assert "X-" in job.gcode or "X-3" in job.gcode or "X-3.3" in job.gcode
    job.validate()
    data = job.to_dict()
    assert data["strategy"] == "facing"
    restored = ToolpathJob.from_dict(data)
    assert restored.strategy == "facing"
    restored.generate()
    assert restored.gcode


def test_create_toolpath_from_part_prefers_body_mesh():
    """When Part.recompute yields a real mesh, stock bbox comes from its vertices."""
    sketch = create_rectangle_sketch(width=40.0, height=20.0, name="Base")
    hist = FeatureHistory()
    hist.add_extrude(ExtrudeFeature(sketch_id=sketch.id, distance=5.0))
    part = Part(name="Plate", sketches={sketch.id: sketch}, feature_history=hist)

    body = part.recompute()
    assert body is not None
    assert len(body.vertices) >= 8

    job = create_toolpath_from_part(part, tool_diameter=6.0)
    assert job.width == pytest.approx(40.0)
    assert job.height == pytest.approx(20.0)
    assert job.depth == pytest.approx(5.0)
    assert job.metadata.get("bbox_source") == "body_mesh"


def test_create_toolpath_from_part_bbox():
    sketch = create_rectangle_sketch(width=40.0, height=20.0, name="Base")
    hist = FeatureHistory()
    hist.add_extrude(ExtrudeFeature(sketch_id=sketch.id, distance=5.0))
    part = Part(name="Plate", sketches={sketch.id: sketch}, feature_history=hist)

    job = create_toolpath_from_part(
        part,
        tool_diameter=6.0,
        strategy="concentric",
        depth_of_cut=1.0,
    )
    assert job.width == pytest.approx(40.0)
    assert job.height == pytest.approx(20.0)
    assert job.depth == pytest.approx(5.0)
    assert job.strategy == "concentric"
    assert job.metadata.get("source_part_id") == part.id
    assert job.metadata.get("stock_driven") is True
    assert job.metadata.get("bbox_source") == "body_mesh"
    job.generate()
    assert job.gcode
    job.validate()


def test_create_toolpath_from_part_material_stock():
    sketch = create_rectangle_sketch(width=30.0, height=15.0)
    hist = FeatureHistory()
    hist.add_extrude(ExtrudeFeature(sketch_id=sketch.id, distance=3.0))
    part = Part(
        name="SheetPart",
        sketches={sketch.id: sketch},
        feature_history=hist,
        material={"name": "MDF", "width": 100.0, "length": 60.0, "thickness": 19.0},
    )

    job = create_toolpath_from_part(part, tool_diameter=8.0, strategy="facing")
    # Material stock wins
    assert job.width == pytest.approx(100.0)
    assert job.height == pytest.approx(60.0)
    assert job.depth == pytest.approx(19.0)
    assert job.strategy == "facing"
    job.generate()
    assert job.gcode
    assert job.estimated_length > 0


def test_create_toolpath_from_part_with_margin():
    sketch = create_rectangle_sketch(width=10.0, height=10.0)
    hist = FeatureHistory()
    hist.add_extrude(ExtrudeFeature(sketch_id=sketch.id, distance=2.0))
    part = Part(name="Small", sketches={sketch.id: sketch}, feature_history=hist)

    job = create_toolpath_from_part(
        part, tool_diameter=4.0, stock_margin=2.0, strategy="zigzag"
    )
    assert job.width == pytest.approx(14.0)
    assert job.height == pytest.approx(14.0)
    assert job.depth == pytest.approx(2.0)


def test_create_toolpath_from_part_no_geometry_raises():
    part = Part(name="Empty")
    with pytest.raises(ToolpathValidationError):
        create_toolpath_from_part(part, tool_diameter=6.0)


def test_create_toolpath_from_part_material_store_resolution():
    store = MaterialStore()
    store.add("Aluminum Stock", width=80.0, length=40.0, thickness=10.0, type="solid")
    sketch = create_rectangle_sketch(width=20.0, height=10.0)
    hist = FeatureHistory()
    hist.add_extrude(ExtrudeFeature(sketch_id=sketch.id, distance=2.0))
    part = Part(
        name="AluPart",
        sketches={sketch.id: sketch},
        feature_history=hist,
        material="Aluminum Stock",
    )
    job = create_toolpath_from_part(part, tool_diameter=6.0, material_store=store)
    assert job.width == pytest.approx(80.0)
    assert job.height == pytest.approx(40.0)
    assert job.depth == pytest.approx(10.0)


def test_bbox_from_part_sketch_fallback():
    """When no body mesh exists, stock dims come from sketch points + extrude distance."""
    from pymodeler.core.toolpath import _bbox_from_part
    from pymodeler.core.sketch import create_rectangle_sketch

    sketch = create_rectangle_sketch(width=30.0, height=12.0, name="OnlySketch")
    hist = FeatureHistory()
    hist.add_extrude(ExtrudeFeature(sketch_id=sketch.id, distance=7.5))
    part = Part(name="SketchOnly", sketches={sketch.id: sketch}, feature_history=hist)

    # Force no body so the sketch-extent path is exercised
    part._body = None
    # Patch recompute to keep body empty
    part.recompute = lambda: None  # type: ignore

    w, h, d = _bbox_from_part(part)
    assert w == pytest.approx(30.0)
    assert h == pytest.approx(12.0)
    assert d == pytest.approx(7.5)


def test_bbox_from_part_uses_get_body_aabb():
    """Body AABB helpers are preferred over sketch extents."""
    from pymodeler.core.toolpath import _bbox_from_part
    from pymodeler.core.mesh import create_cube

    part = Part(name="WithBody")
    part._body = create_cube(size=22.0)
    w, h, d = _bbox_from_part(part)
    assert w == pytest.approx(22.0)
    assert h == pytest.approx(22.0)
    assert d == pytest.approx(22.0)
