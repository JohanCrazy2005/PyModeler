"""Tests that adding a sketch creates a placeholder feature in history."""

from pymodeler.core.part import Part
from pymodeler.core.sketch import create_sketch_on_plane


def test_sketch_placeholder_in_history():
    part = Part(name="Test")
    plane = {
        "origin": [0.0, 0.0, 0.0],
        "x_axis": [1.0, 0.0, 0.0],
        "y_axis": [0.0, 1.0, 0.0],
    }
    sketch = create_sketch_on_plane(plane, name="XY Sketch")
    assert len(part.feature_history.features) == 0
    part.add_sketch(sketch)
    assert len(part.feature_history.features) == 1
    feat = part.feature_history.features[0]
    assert feat["type"] == "sketch"
    assert feat["sketch_id"] == sketch.id
    assert feat["name"] == "XY Sketch"
    # Round-trip preserves both
    data = part.to_dict()
    restored = Part.from_dict(data)
    assert len(restored.sketches) == 1
    assert len(restored.feature_history.features) == 1
    assert restored.feature_history.features[0]["type"] == "sketch"
    assert restored.feature_history.features[0]["sketch_id"] == sketch.id
    # Recompute ignores the placeholder and returns None (no solid features)
    assert restored.recompute() is None
