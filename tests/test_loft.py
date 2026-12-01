"""Tests for LoftFeature."""
import pytest
from pymodeler.core import LoftFeature, Sketch, create_rectangle_sketch, FeatureHistory
from pymodeler.core.mesh import Mesh


def test_loft_schema_and_construction():
    s1 = create_rectangle_sketch(width=10, height=5, name="bot")
    s2 = create_rectangle_sketch(width=6, height=3, name="top")
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], name="TestLoft", sections=2)
    assert feat.type == "loft"
    assert feat.sketch_ids == [s1.id, s2.id]
    data = feat.to_dict()
    assert data["type"] == "loft"
    assert data["sketch_ids"] == [s1.id, s2.id]
    # Round-trip
    feat2 = LoftFeature.from_dict(data)
    assert feat2.id == feat.id
    assert feat2.sections == 2


def test_loft_generate_mesh():
    s1 = create_rectangle_sketch(width=8, height=8)
    s2 = create_rectangle_sketch(width=4, height=4)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], sections=1)
    mesh = feat.generate_mesh([s1, s2])
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) >= 8
    assert len(mesh.faces) >= 4
    # Should have vertices at different Z
    zs = [v[2] for v in mesh.vertices]
    assert max(zs) > min(zs)


def test_loft_three_sections():
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    s3 = create_rectangle_sketch(width=2, height=2)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id, s3.id], sections=1)
    mesh = feat.generate_mesh([s1, s2, s3])
    assert len(mesh.vertices) >= 12
    assert len(mesh.faces) > 0


def test_loft_in_history():
    s1 = create_rectangle_sketch(width=5, height=5)
    s2 = create_rectangle_sketch(width=3, height=3)
    hist = FeatureHistory()
    feat = LoftFeature(sketch_ids=[s1.id, s2.id])
    hist.add(feat.to_dict())
    meshes = hist.recompute_meshes({s1.id: s1, s2.id: s2})
    assert feat.id in meshes
    assert len(meshes[feat.id].vertices) > 0
