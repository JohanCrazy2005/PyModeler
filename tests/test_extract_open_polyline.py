"""Tests for sketch open polyline extraction used by Contour Flange."""
import numpy as np

from pymodeler.core.sketch import Sketch, extract_open_polyline


def test_extract_open_polyline_simple_chain():
    sk = Sketch(name="Open Lip")
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(10, 0)
    p3 = sk.add_point(10, 5)
    sk.add_line(p1, p2)
    sk.add_line(p2, p3)
    pts = extract_open_polyline(sk)
    assert len(pts) == 3
    assert np.allclose(pts[0], [0, 0, 0])
    assert np.allclose(pts[1], [10, 0, 0])
    assert np.allclose(pts[2], [10, 5, 0])


def test_extract_open_polyline_on_offset_plane():
    plane = {
        "origin": [5.0, 0.0, 2.0],
        "x_axis": [1.0, 0.0, 0.0],
        "y_axis": [0.0, 0.0, 1.0],
    }
    sk = Sketch(name="Raised", plane=plane)
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(8, 3)
    sk.add_line(p1, p2)
    pts = extract_open_polyline(sk)
    assert len(pts) == 2
    assert np.allclose(pts[0], [5, 0, 2])
    assert np.allclose(pts[1], [13, 0, 5])


def test_extract_open_polyline_rejects_closed_or_empty():
    sk = Sketch()
    assert extract_open_polyline(sk) == []
    # Closed rectangle-like should be rejected (more than 2 ends or cycle)
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(1, 0)
    p3 = sk.add_point(1, 1)
    p4 = sk.add_point(0, 1)
    sk.add_line(p1, p2)
    sk.add_line(p2, p3)
    sk.add_line(p3, p4)
    sk.add_line(p4, p1)
    assert extract_open_polyline(sk) == []


def test_extract_open_polyline_single_line():
    sk = Sketch()
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(4, 0)
    sk.add_line(p1, p2)
    pts = extract_open_polyline(sk)
    assert len(pts) == 2
    assert np.allclose(pts[0], [0, 0, 0])
    assert np.allclose(pts[1], [4, 0, 0])
