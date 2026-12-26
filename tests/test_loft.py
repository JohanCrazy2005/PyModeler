"""Tests for LoftFeature."""
import pytest
from pymodeler.core import LoftFeature, Sketch, create_rectangle_sketch, FeatureHistory
from pymodeler.core.mesh import Mesh


def test_loft_schema_and_construction():
    s1 = create_rectangle_sketch(width=10, height=5, name="bot")
    s2 = create_rectangle_sketch(width=6, height=3, name="top")
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], name="TestLoft", sections=2, resample_count=12, start_offset=1)
    assert feat.type == "loft"
    assert feat.sketch_ids == [s1.id, s2.id]
    assert feat.resample_count == 12
    assert feat.start_offset == 1
    data = feat.to_dict()
    assert data["type"] == "loft"
    assert data["sketch_ids"] == [s1.id, s2.id]
    assert data["resample_count"] == 12
    # Round-trip
    feat2 = LoftFeature.from_dict(data)
    assert feat2.id == feat.id
    assert feat2.sections == 2
    assert feat2.resample_count == 12
    assert feat2.start_offset == 1


def test_loft_generate_mesh():
    s1 = create_rectangle_sketch(width=8, height=8)
    s2 = create_rectangle_sketch(width=4, height=4)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], sections=1, resample_count=16)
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
    feat = LoftFeature(sketch_ids=[s1.id, s2.id, s3.id], sections=1, resample_count=0)  # auto
    mesh = feat.generate_mesh([s1, s2, s3])
    assert len(mesh.vertices) >= 12
    assert len(mesh.faces) > 0


def test_loft_in_history():
    s1 = create_rectangle_sketch(width=5, height=5)
    s2 = create_rectangle_sketch(width=3, height=3)
    hist = FeatureHistory()
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], resample_count=8)
    hist.add(feat.to_dict())
    meshes = hist.recompute_meshes({s1.id: s1, s2.id: s2})
    assert feat.id in meshes
    assert len(meshes[feat.id].vertices) > 0


def test_loft_with_guide_rails():
    """Optional guide rails shift intermediate stations."""
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    guides = [[[0.0, 0.0, 0.0], [2.0, 0.0, 0.5], [0.0, 0.0, 1.0]]]
    feat = LoftFeature(
        sketch_ids=[s1.id, s2.id],
        guide_rails=guides,
        resample_count=12,
        sections=2,
    )
    assert feat.guide_rails == guides
    mesh = feat.generate_mesh([s1, s2])
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) >= 24
    # Round-trip preserves guide_rails
    data = feat.to_dict()
    assert "guide_rails" in data
    feat2 = LoftFeature.from_dict(data)
    assert feat2.guide_rails == guides


def test_loft_resampling_reduces_twist_potential():
    # Profiles with different point counts
    s1 = create_rectangle_sketch(width=10, height=10)  # 4 points typically
    s2 = create_rectangle_sketch(width=5, height=5)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], resample_count=20, start_offset=2)
    mesh = feat.generate_mesh([s1, s2])
    assert len(mesh.vertices) > 20
    # All stations should have consistent point count
    # (implicit via successful mesh generation)


def test_loft_guide_closed_flag_roundtrip_and_mesh():
    """guide_closed is schema-validated, round-trips, and does not break mesh generation."""
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    guides = [[[0.0, 0.0, 0.0], [1.0, 1.0, 0.5], [0.0, 2.0, 1.0]]]
    feat = LoftFeature(
        sketch_ids=[s1.id, s2.id],
        guide_rails=guides,
        guide_closed=True,
        sections=3,
        resample_count=12,
    )
    assert feat.guide_closed is True
    data = feat.to_dict()
    assert data.get("guide_closed") is True
    feat2 = LoftFeature.from_dict(data)
    assert feat2.guide_closed is True
    mesh = feat.generate_mesh([s1, s2])
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) > 0
