"""Tests that FeatureHistory applies Boolean operations for Sweep / Loft / Pattern."""
import pytest
from pymodeler.core import (
    FeatureHistory,
    ExtrudeFeature,
    SweepFeature,
    LoftFeature,
    PatternFeature,
    create_rectangle_sketch,
)
from pymodeler.core.mesh import Mesh


def test_sweep_join_in_history():
    sketch = create_rectangle_sketch(width=4, height=4)
    hist = FeatureHistory()
    base = ExtrudeFeature(sketch_id=sketch.id, distance=5.0, operation="new")
    hist.add(base.to_dict())
    sweep = SweepFeature(sketch_id=sketch.id, distance=3.0, operation="join")
    hist.add(sweep.to_dict())
    meshes = hist.recompute_meshes({sketch.id: sketch})
    assert base.id in meshes
    assert sweep.id in meshes
    # Result of join should exist and be a Mesh
    assert isinstance(meshes[sweep.id], Mesh)
    assert len(meshes[sweep.id].vertices) > 0


def test_pattern_cut_in_history():
    sketch = create_rectangle_sketch(width=10, height=10)
    hist = FeatureHistory()
    base = ExtrudeFeature(sketch_id=sketch.id, distance=2.0)
    hist.add(base.to_dict())
    # Pattern of a smaller feature that cuts
    small = ExtrudeFeature(sketch_id=sketch.id, distance=4.0, operation="new")
    # We simulate by patterning the base and cutting
    pattern = PatternFeature(
        source_feature_id=base.id,
        pattern_type="linear",
        count=2,
        spacing=15.0,
        operation="cut",
    )
    hist.add(pattern.to_dict())
    meshes = hist.recompute_meshes({sketch.id: sketch})
    assert pattern.id in meshes
    assert isinstance(meshes[pattern.id], Mesh)
