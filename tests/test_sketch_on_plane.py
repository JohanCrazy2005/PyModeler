"""Tests for sketch-on-plane workflow helpers."""

import pytest

from pymodeler.core.mesh import create_cube
from pymodeler.core.sketch import plane_from_face, create_sketch_on_plane, Sketch


def test_plane_from_face_cube():
    mesh = create_cube()
    # Face 0 of a unit cube (typically bottom or side)
    plane = plane_from_face(mesh, 0)
    assert "origin" in plane and len(plane["origin"]) == 3
    assert "x_axis" in plane and "y_axis" in plane
    # Axes should be roughly unit length
    import numpy as np
    x = np.asarray(plane["x_axis"])
    y = np.asarray(plane["y_axis"])
    assert abs(np.linalg.norm(x) - 1.0) < 1e-5
    assert abs(np.linalg.norm(y) - 1.0) < 1e-5
    # Orthogonal
    assert abs(np.dot(x, y)) < 1e-5


def test_create_sketch_on_plane():
    mesh = create_cube()
    plane = plane_from_face(mesh, 1)
    sketch = create_sketch_on_plane(plane, name="FaceSketch")
    assert isinstance(sketch, Sketch)
    assert sketch.name == "FaceSketch"
    assert sketch.plane == plane
    sketch.validate()


def test_invalid_face():
    mesh = create_cube()
    with pytest.raises(ValueError):
        plane_from_face(mesh, 999)
