"""Tests that gizmo drags can apply parametric intent back to sketches."""

import math
import numpy as np
import pytest

from pymodeler.core import Part, Sketch, Scene, SceneObject, create_cube, Transform
from pymodeler.core.parametric_transform import apply_translation_to_part_sketches
from pymodeler.render.viewport import ViewportWidget


def test_parametric_translation_intent_on_drag():
    """When a SceneObject carries a parametric_part, drag updates the sketches."""
    part = Part(name="Moved")
    sk = Sketch(name="Base")
    sk.add_point(0.0, 0.0)
    part.add_sketch(sk)

    scene = Scene()
    obj = SceneObject(name="Body", mesh=create_cube())
    obj.metadata["parametric_part"] = part
    scene.add_object(obj)
    scene.select(obj)

    vp = ViewportWidget()
    vp.set_scene(scene)
    vp.gizmo_mode = "translate"
    vp._gizmo_axis = 0
    vp._drag_start_mouse = type("P", (), {"x": lambda self: 400, "y": lambda self: 300})()
    vp._drag_start_transform = Transform(location=[0.0, 0.0, 0.0])

    class FakePos:
        def x(self): return 450
        def y(self): return 300

    # Capture original point
    orig_x = sk.entities[0]["x"]
    vp._apply_gizmo_drag(FakePos())
    # Sketch point should have moved (constraint-free)
    assert sk.entities[0]["x"] != orig_x
    sk.validate()
