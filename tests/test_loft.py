"""Tests for LoftFeature."""

from pymodeler.core import LoftFeature, Sketch, create_rectangle_sketch, FeatureHistory
from pymodeler.core.mesh import Mesh


def test_loft_basic_roundtrip():
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], name="TestLoft", sections=2, resample_count=12, start_offset=1)
    assert feat.type == "loft"
    assert feat.sections == 2
    assert feat.resample_count == 12
    assert feat.start_offset == 1
    data = feat.to_dict()
    assert data["type"] == "loft"
    assert data["resample_count"] == 12
    assert data["start_offset"] == 1
    feat2 = LoftFeature.from_dict(data)
    assert feat2.id == feat.id
    assert feat2.sections == 2
    assert feat2.resample_count == 12


def test_loft_generate_mesh_simple():
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=8, height=8)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], sections=1, resample_count=16)
    mesh = feat.generate_mesh([s1, s2])
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) > 0
    assert len(mesh.faces) > 0


def test_loft_auto_resample():
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    s3 = create_rectangle_sketch(width=4, height=4)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id, s3.id], sections=1, resample_count=0)  # auto
    mesh = feat.generate_mesh([s1, s2, s3])
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) > 0


def test_loft_with_start_offset():
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], resample_count=8)
    mesh1 = feat.generate_mesh([s1, s2])
    feat.start_offset = 2
    mesh2 = feat.generate_mesh([s1, s2])
    # Different offset should generally produce different vertex ordering / positions
    assert len(mesh1.vertices) == len(mesh2.vertices)


def test_loft_guide_rails():
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    guides = [[[0.0, 0.0, 0.0], [0.0, 5.0, 0.5], [0.0, 10.0, 1.0]]]
    feat = LoftFeature(
        sketch_ids=[s1.id, s2.id],
        guide_rails=guides,
        sections=3,
        resample_count=12,
    )
    data = feat.to_dict()
    assert "guide_rails" in data
    feat2 = LoftFeature.from_dict(data)
    assert feat2.guide_rails == guides
    mesh = feat.generate_mesh([s1, s2])
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) > 0


def test_loft_start_offset_roll():
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=6, height=6)
    feat = LoftFeature(sketch_ids=[s1.id, s2.id], resample_count=20, start_offset=2)
    mesh = feat.generate_mesh([s1, s2])
    assert isinstance(mesh, Mesh)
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


def test_loft_resample_method_roundtrip_and_mesh():
    """resample_method is schema-validated, round-trips, and both methods produce meshes."""
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=8, height=8)
    for method in ("arc_length", "uniform"):
        feat = LoftFeature(
            sketch_ids=[s1.id, s2.id],
            resample_method=method,
            resample_count=16,
            sections=2,
        )
        assert feat.resample_method == method
        data = feat.to_dict()
        if method != "arc_length":
            assert data.get("resample_method") == method
        else:
            assert "resample_method" not in data or data.get("resample_method") == "arc_length"
        feat2 = LoftFeature.from_dict(data)
        assert feat2.resample_method == method
        mesh = feat.generate_mesh([s1, s2])
        assert isinstance(mesh, Mesh)
        assert len(mesh.vertices) > 0
        assert len(mesh.faces) > 0


def test_loft_ruled_mode_forces_straight_connections():
    """ruled=True produces fewer stations (straight ruled loft) than sections>1."""
    s1 = create_rectangle_sketch(width=10, height=10)
    s2 = create_rectangle_sketch(width=8, height=8)
    feat_smooth = LoftFeature(sketch_ids=[s1.id, s2.id], sections=4, resample_count=8)
    mesh_smooth = feat_smooth.generate_mesh([s1, s2])
    feat_ruled = LoftFeature(sketch_ids=[s1.id, s2.id], sections=4, resample_count=8, ruled=True)
    assert feat_ruled.ruled is True
    data = feat_ruled.to_dict()
    assert data.get("ruled") is True
    feat2 = LoftFeature.from_dict(data)
    assert feat2.ruled is True
    mesh_ruled = feat_ruled.generate_mesh([s1, s2])
    assert isinstance(mesh_ruled, Mesh)
    # Ruled has fewer vertices (only the two original profiles)
    assert len(mesh_ruled.vertices) < len(mesh_smooth.vertices)
    # End conditions round-trip
    feat_cond = LoftFeature(
        sketch_ids=[s1.id, s2.id],
        start_condition="tangent",
        end_condition="curvature",
    )
    assert feat_cond.start_condition == "tangent"
    assert feat_cond.end_condition == "curvature"
    data_c = feat_cond.to_dict()
    assert data_c.get("start_condition") == "tangent"
    assert data_c.get("end_condition") == "curvature"
    feat_c2 = LoftFeature.from_dict(data_c)
    assert feat_c2.start_condition == "tangent"
    assert feat_c2.end_condition == "curvature"
    mesh_c = feat_cond.generate_mesh([s1, s2])
    assert isinstance(mesh_c, Mesh)
