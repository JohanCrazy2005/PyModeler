"""Basic tests for the Sketch data model and helpers."""

import pytest

from pymodeler.core.sketch import Sketch, create_rectangle_sketch, extract_simple_profiles, validate_sketch_data


def test_create_rectangle_and_validate():
    sk = create_rectangle_sketch(width=10, height=5)
    sk.validate()
    data = sk.to_dict()
    validate_sketch_data(data)
    assert len(sk.entities) == 8  # 4 points + 4 lines
    profiles = extract_simple_profiles(sk)
    assert any(p["type"] == "polygon" for p in profiles)


def test_add_circle_and_arc():
    sk = Sketch("circles")
    c = sk.add_point(0, 0, fixed=True)
    sk.add_circle(c, 3.0)
    sk.add_arc(c, 5.0, 0, 90)
    sk.validate()
    assert len([e for e in sk.entities if e["type"] in ("circle", "arc")]) == 2


def test_roundtrip():
    sk = create_rectangle_sketch()
    restored = Sketch.from_dict(sk.to_dict())
    assert restored.id == sk.id
    assert len(restored.entities) == len(sk.entities)
