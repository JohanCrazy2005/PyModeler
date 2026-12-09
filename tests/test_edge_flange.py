"""Tests for EdgeFlangeFeature and completed BaseFlange wiring."""
import pytest

from pymodeler.core.flange_feature import (
    BaseFlangeFeature,
    EdgeFlangeFeature,
    validate_edge_flange_data,
)
from pymodeler.core.sketch import create_rectangle_sketch
from pymodeler.core.sheet_metal import create_default_sheet_metal_rules
from pymodeler.core.features import FeatureHistory
from pymodeler.core.part import Part


def test_edge_flange_schema_and_roundtrip():
    data = {
        "id": "ef1",
        "type": "edge_flange",
        "edge_start": [0, 0, 0],
        "edge_end": [10, 0, 0],
        "distance": 15.0,
        "angle_deg": 90,
        "rule_name": "Mild Steel 1.5mm",
        "name": "Side",
    }
    validate_edge_flange_data(data)
    feat = EdgeFlangeFeature.from_dict(data)
    d = feat.to_dict()
    assert d["type"] == "edge_flange"
    assert feat.resolved_distance() == 15.0
    assert feat.resolved_angle() == 90
    assert feat.resolved_thickness() == 1.5


def test_edge_flange_generates_mesh():
    store = create_default_sheet_metal_rules()
    feat = EdgeFlangeFeature(
        edge_start=[0, 0, 0],
        edge_end=[20, 0, 0],
        distance=10.0,
        angle_deg=90.0,
        rule_name="Aluminum 2.0mm",
        rule_store=store,
    )
    mesh = feat.generate_mesh()
    assert mesh is not None
    assert len(mesh.vertices) == 8
    assert len(mesh.faces) == 6
    # Bounding box roughly matches edge length x distance x thickness
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    zs = [v[2] for v in mesh.vertices]
    assert max(xs) - min(xs) == pytest.approx(20.0, abs=0.1)
    # Thickness is 2.0; the other dimension is the flange distance
    dims = sorted([max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)])
    assert dims[0] == pytest.approx(2.0, abs=0.2)  # thickness
    assert dims[1] == pytest.approx(10.0, abs=0.5) or dims[2] == pytest.approx(10.0, abs=0.5)


def test_edge_flange_in_history_and_part():
    feat = EdgeFlangeFeature(
        edge_start=[0, 0, 0],
        edge_end=[5, 0, 0],
        distance=8.0,
        thickness=1.5,
        name="Lip",
    )
    hist = FeatureHistory()
    hist.add_edge_flange(feat)
    part = Part(feature_history=hist)
    body = part.recompute()
    assert body is not None
    assert len(body.vertices) == 8


def test_base_flange_wiring_complete():
    sk = create_rectangle_sketch(5, 5)
    feat = BaseFlangeFeature(sk.id, thickness=2.0, name="Sheet")
    hist = FeatureHistory()
    hist.add_flange(feat)
    part = Part(sketches={sk.id: sk}, feature_history=hist)
    body = part.recompute()
    assert body is not None
    assert len(body.vertices) >= 8
