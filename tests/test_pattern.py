"""Tests for PatternFeature (linear and circular)."""
import pytest
from pymodeler.core import (
    PatternFeature,
    ExtrudeFeature,
    Sketch,
    create_rectangle_sketch,
    FeatureHistory,
)
from pymodeler.core.mesh import Mesh


def test_pattern_schema_and_construction():
    sketch = create_rectangle_sketch(width=10, height=5)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=5.0)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=3,
        spacing=15.0,
        direction=[1, 0, 0],
        name="TestPattern",
    )
    assert feat.type == "pattern"
    assert feat.pattern_type == "linear"
    data = feat.to_dict()
    assert data["type"] == "pattern"
    assert data["count"] == 3
    # Round-trip
    feat2 = PatternFeature.from_dict(data)
    assert feat2.id == feat.id
    assert feat2.spacing == 15.0


def test_linear_pattern_mesh():
    sketch = create_rectangle_sketch(width=4, height=4)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=2.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=3,
        spacing=10.0,
        direction=[1.0, 0.0, 0.0],
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    # Original + 2 copies
    assert len(mesh.vertices) == len(source.vertices) * 3
    assert len(mesh.faces) == len(source.faces) * 3
    # Check that instances are spaced along X
    xs = [v[0] for v in mesh.vertices]
    assert max(xs) - min(xs) > 15.0  # rough span


def test_circular_pattern_mesh():
    sketch = create_rectangle_sketch(width=2, height=2)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="circular",
        count=4,
        angle=360.0,
        axis_point=[0.0, 0.0, 0.0],
        axis_direction=[0.0, 0.0, 1.0],
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == len(source.vertices) * 4
    assert len(mesh.faces) == len(source.faces) * 4


def test_pattern_in_history():
    sketch = create_rectangle_sketch(width=5, height=5)
    hist = FeatureHistory()
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=3.0)
    hist.add(extrude.to_dict())
    pattern = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=2,
        spacing=8.0,
    )
    hist.add(pattern.to_dict())
    meshes = hist.recompute_meshes({sketch.id: sketch})
    assert extrude.id in meshes
    assert pattern.id in meshes
    assert len(meshes[pattern.id].vertices) == len(meshes[extrude.id].vertices) * 2
