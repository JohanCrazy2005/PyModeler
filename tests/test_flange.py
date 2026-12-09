"""Tests for BaseFlangeFeature."""
import pytest

from pymodeler.core.flange_feature import BaseFlangeFeature, validate_flange_data
from pymodeler.core.sketch import create_rectangle_sketch
from pymodeler.core.sheet_metal import create_default_sheet_metal_rules
from pymodeler.core.features import FeatureHistory
from pymodeler.core.part import Part


def test_flange_schema_and_roundtrip():
    data = {
        "id": "flange_test",
        "type": "flange",
        "sketch_id": "sk1",
        "rule_name": "Mild Steel 1.5mm",
        "thickness": 1.5,
        "name": "Base",
    }
    validate_flange_data(data)
    feat = BaseFlangeFeature.from_dict(data)
    assert feat.to_dict()["type"] == "flange"
    assert feat.resolved_thickness() == 1.5


def test_flange_uses_rule_thickness():
    store = create_default_sheet_metal_rules()
    feat = BaseFlangeFeature("sk1", rule_name="Aluminum 2.0mm", rule_store=store)
    assert feat.resolved_thickness() == 2.0


def test_flange_generates_mesh():
    sk = create_rectangle_sketch(10, 20, name="rect")
    feat = BaseFlangeFeature(sk.id, thickness=1.5)
    mesh = feat.generate_mesh(sk)
    assert mesh is not None
    assert len(mesh.vertices) >= 8
    assert len(mesh.faces) >= 4
    # Thickness in Z
    zs = [v[2] for v in mesh.vertices]
    assert max(zs) - min(zs) == pytest.approx(1.5)


def test_flange_in_history_and_part():
    sk = create_rectangle_sketch(5, 5)
    feat = BaseFlangeFeature(sk.id, thickness=2.0, name="Sheet")
    hist = FeatureHistory()
    hist.add_flange(feat)
    part = Part(sketches={sk.id: sk}, feature_history=hist)
    body = part.recompute()
    assert body is not None
    assert len(body.vertices) > 0
