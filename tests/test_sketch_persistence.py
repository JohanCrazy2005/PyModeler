"""Tests for sketch persistence into the active Part."""

import pytest

from pymodeler.core.part import Part
from pymodeler.core.sketch import create_sketch_on_plane


def test_sketch_added_to_part():
    part = Part(name="Test")
    plane = {
        "origin": [0.0, 0.0, 0.0],
        "x_axis": [1.0, 0.0, 0.0],
        "y_axis": [0.0, 1.0, 0.0],
    }
    sketch = create_sketch_on_plane(plane, name="XY Sketch")
    assert len(part.sketches) == 0
    part.add_sketch(sketch)
    assert len(part.sketches) == 1
    assert sketch.id in part.sketches
    assert part.sketches[sketch.id].name == "XY Sketch"
    # Survives round-trip
    data = part.to_dict()
    restored = Part.from_dict(data)
    assert len(restored.sketches) == 1
    assert restored.sketches[sketch.id].name == "XY Sketch"
