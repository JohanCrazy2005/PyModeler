"""Tests for multi-body joinery hole generation with local placement.

These tests exercise the pure placement helper so they run without a full Qt context.
"""

from __future__ import annotations

import numpy as np

from pymodeler.core.mesh import create_cube
from pymodeler.core.part import Part
from pymodeler.core.scene import SceneObject, Transform
from pymodeler.core.features_core_b import HoleFeature
from pymodeler.core.joinery import place_holes_into_parts


def test_place_holes_transforms_world_center_to_local():
    """World-space hole centers are transformed back to the object's local space
    and the HoleFeature is added to the Part belonging to that SceneObject.
    """
    part = Part(name="TestPart")
    mesh = create_cube(size=100.0)
    obj = SceneObject(
        "Obj",
        mesh,
        Transform(location=[200.0, 50.0, 0.0]),
    )
    obj.metadata["part"] = part

    # A hole whose center is in world space (cube local origin is at 200,50,0 in world)
    hole = HoleFeature(diameter=8.0, depth=30.0, center=[200.0, 50.0, 0.0], name="TestHole")

    added = place_holes_into_parts([hole], obj, part)
    assert added == 1
    assert len(part.feature_history.features) == 1

    stored = part.feature_history.features[0]
    assert stored["type"] == "hole"
    center = stored["center"]
    # Local center should be near [0, 0, 0]
    assert abs(center[0]) < 1e-3
    assert abs(center[1]) < 1e-3
    assert abs(center[2]) < 1e-3


def test_place_holes_uses_correct_part_for_translated_body():
    """Multiple holes on a translated body land in that body's Part with local coords."""
    part_a = Part(name="A")
    part_b = Part(name="B")

    obj_b = SceneObject(
        "B",
        create_cube(size=80.0),
        Transform(location=[150.0, 0.0, 30.0]),
    )
    obj_b.metadata["part"] = part_b

    holes = [
        HoleFeature(diameter=6.0, center=[150.0, 0.0, 30.0]),
        HoleFeature(diameter=6.0, center=[160.0, 10.0, 30.0]),
    ]
    added = place_holes_into_parts(holes, obj_b, part_b)
    assert added == 2
    assert len(part_b.feature_history.features) == 2
    assert len(part_a.feature_history.features) == 0  # untouched

    for f in part_b.feature_history.features:
        c = f["center"]
        # Local x should be around 0–10, not 150
        assert c[0] < 20.0
