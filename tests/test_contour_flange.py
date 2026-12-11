"""Tests for ContourFlangeFeature (multi-edge / open profile sheet-metal flange)."""
import pytest

from pymodeler.core.flange_feature import (
    ContourFlangeFeature,
    validate_contour_flange_data,
)
from pymodeler.core.sheet_metal import create_default_sheet_metal_rules
from pymodeler.core.features import FeatureHistory
from pymodeler.core.part import Part


def test_contour_flange_schema_and_roundtrip():
    data = {
        "id": "cf1",
        "type": "contour_flange",
        "points": [[0, 0, 0], [10, 0, 0], [10, 10, 0]],
        "distance": 12.0,
        "angle_deg": 90,
        "rule_name": "Mild Steel 1.5mm",
        "name": "Corner",
    }
    validate_contour_flange_data(data)
    feat = ContourFlangeFeature.from_dict(data)
    d = feat.to_dict()
    assert d["type"] == "contour_flange"
    assert len(feat.points) == 3
    assert feat.resolved_distance() == 12.0
    assert feat.resolved_angle() == 90
    assert feat.resolved_thickness() == 1.5


def test_contour_flange_generates_mesh():
    store = create_default_sheet_metal_rules()
    feat = ContourFlangeFeature(
        points=[[0, 0, 0], [20, 0, 0], [20, 15, 0]],
        distance=8.0,
        angle_deg=90.0,
        rule_name="Aluminum 2.0mm",
        rule_store=store,
    )
    mesh = feat.generate_mesh()
    assert mesh is not None
    # Two segments → roughly 16 vertices (8 each) before any merge
    assert len(mesh.vertices) >= 8
    assert len(mesh.faces) >= 6
    # Should span the contour extents in some axes
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    assert max(xs) - min(xs) > 15
    assert max(ys) - min(ys) > 5


def test_contour_flange_in_history_and_part():
    feat = ContourFlangeFeature(
        points=[[0, 0, 0], [5, 0, 0], [5, 5, 0]],
        distance=6.0,
        thickness=1.5,
        name="LipContour",
    )
    hist = FeatureHistory()
    hist.add_contour_flange(feat)
    part = Part(feature_history=hist)
    body = part.recompute()
    assert body is not None
    assert len(body.vertices) >= 8


def test_contour_flange_per_segment_angles():
    """Per-segment angles override the uniform angle_deg."""
    pts = [[0, 0, 0], [10, 0, 0], [10, 10, 0]]
    feat = ContourFlangeFeature(
        points=pts,
        distance=5.0,
        angle_deg=90.0,
        angles_deg=[45.0, 120.0],
        thickness=1.0,
    )
    assert feat.resolved_angle_for_segment(0) == 45.0
    assert feat.resolved_angle_for_segment(1) == 120.0
    mesh = feat.generate_mesh()
    assert mesh is not None
    assert len(mesh.vertices) >= 8

    # Round-trip preserves angles_deg
    d = feat.to_dict()
    assert "angles_deg" in d
    assert d["angles_deg"] == [45.0, 120.0]
    feat2 = ContourFlangeFeature.from_dict(d)
    assert feat2.resolved_angle_for_segment(0) == 45.0
    assert feat2.resolved_angle_for_segment(1) == 120.0


def test_contour_flange_single_segment_matches_edge():
    """A two-point contour should behave like a single edge flange."""
    pts = [[0, 0, 0], [10, 0, 0]]
    feat = ContourFlangeFeature(points=pts, distance=5.0, thickness=1.0)
    mesh = feat.generate_mesh()
    assert len(mesh.vertices) == 8
    assert len(mesh.faces) == 6


def test_contour_flange_generate_flat_pattern():
    """Flat pattern is a rectangle of total segment length by distance.
    With one 90° corner the developed length includes the bend allowance.
    """
    pts = [[0, 0, 0], [10, 0, 0], [10, 10, 0]]
    feat = ContourFlangeFeature(points=pts, distance=6.0, thickness=1.5)
    fp = feat.generate_flat_pattern(include_reliefs=False)
    # straight lengths 10+10 = 20; 90° corner adds BA ≈ 3.1337 for T=1.5, R=1.5, K=0.33
    assert abs(fp["total_length"] - 20.0) > 1.0  # allowance was added
    assert abs(fp["width"] - 6.0) < 1e-6
    assert len(fp["segment_lengths"]) == 2
    assert abs(fp["segment_lengths"][0] - 10.0) < 1e-6
    assert abs(fp["segment_lengths"][1] - 10.0) < 1e-6
    assert len(fp["corner_angles_deg"]) == 1
    assert abs(fp["corner_angles_deg"][0] - 90.0) < 1e-6
    assert len(fp["bend_allowances"]) == 1
    assert fp["bend_allowances"][0] > 0
    # outline length matches total_length
    outline = fp["polylines"][0]
    assert abs(outline[1][0] - fp["total_length"]) < 1e-6
    assert abs(outline[2][1] - 6.0) < 1e-6


def test_contour_flange_flat_pattern_with_reliefs():
    """When include_reliefs=True, notch polylines are added at corners."""
    pts = [[0, 0, 0], [10, 0, 0], [10, 10, 0]]
    feat = ContourFlangeFeature(points=pts, distance=6.0, thickness=1.5)
    fp = feat.generate_flat_pattern(include_reliefs=True, relief_width=2.0, relief_depth=1.5)
    assert len(fp["notches"]) == 1
    assert len(fp["polylines"]) == 2  # outline + one notch
    # notch is closed and has 5 points
    notch = fp["notches"][0]
    assert len(notch) == 5
    assert notch[0] == notch[-1]


# Note: non-positive distance is rejected at construction time by the JSON schema.
