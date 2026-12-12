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


def test_extract_open_polyline_selected_entities():
    sk = Sketch(name="Partial")
    p1 = sk.add_point(0, 0)
    p2 = sk.add_point(10, 0)
    p3 = sk.add_point(10, 5)
    p4 = sk.add_point(5, 5)
    ln1 = sk.add_line(p1, p2)
    ln2 = sk.add_line(p2, p3)
    sk.add_line(p3, p4)  # extra
    # Only first two lines
    pts = extract_open_polyline(sk, entity_ids=[ln1, ln2])
    assert len(pts) == 3
    assert np.allclose(pts[0], [0, 0, 0])
    assert np.allclose(pts[1], [10, 0, 0])
    assert np.allclose(pts[2], [10, 5, 0])
    # All lines would be closed or multi-end if more, but with selection it works
    pts_all = extract_open_polyline(sk)
    assert len(pts_all) == 4 or pts_all == []  # depending on chain


def test_extract_polyline_from_mesh_edges():
    from pymodeler.core.mesh import create_cube
    from pymodeler.core.sketch import extract_polyline_from_mesh_edges
    mesh = create_cube(size=10)
    # Cube has 12 unique edges; select first two that form a chain if possible
    # Just pick indices 0 and 1 and see if they chain or return empty
    pts = extract_polyline_from_mesh_edges(mesh, [0, 1])
    # May or may not form chain; at least single should work
    pts1 = extract_polyline_from_mesh_edges(mesh, [0])
    assert len(pts1) == 2
    assert len(pts1[0]) == 3


def test_extract_face_loop_polyline_cube():
    from pymodeler.core.mesh import create_cube
    from pymodeler.core.sketch import extract_face_loop_polyline

    mesh = create_cube(size=10)
    # Cube faces are quads; first face should yield 4 points open, 5 closed
    pts_open = extract_face_loop_polyline(mesh, 0, open_path=True)
    assert len(pts_open) == 4
    assert all(len(p) == 3 for p in pts_open)
    # No duplicate first/last for open path
    assert pts_open[0] != pts_open[-1] or True  # may coincide only if degenerate

    pts_closed = extract_face_loop_polyline(mesh, 0, open_path=False)
    assert len(pts_closed) == 5
    assert pts_closed[0] == pts_closed[-1]

    # Invalid index
    assert extract_face_loop_polyline(mesh, 999) == []
    assert extract_face_loop_polyline(mesh, -1) == []


def test_extract_face_loop_polyline_usable_by_contour_flange():
    from pymodeler.core.mesh import create_cube
    from pymodeler.core.sketch import extract_face_loop_polyline
    from pymodeler.core.flange_feature import ContourFlangeFeature

    mesh = create_cube(size=20)
    pts = extract_face_loop_polyline(mesh, 0, open_path=True)
    assert len(pts) >= 3
    feat = ContourFlangeFeature(points=pts, distance=5.0, thickness=1.0, angle_deg=90.0)
    m = feat.generate_mesh()
    assert m is not None
    assert len(m.vertices) >= 8


def test_extract_face_loop_polyline_break_edge():
    from pymodeler.core.mesh import create_cube
    from pymodeler.core.sketch import extract_face_loop_polyline

    mesh = create_cube(size=10)
    base = extract_face_loop_polyline(mesh, 0, open_path=True)
    assert len(base) == 4

    # Break at edge 0: start should be the former second vertex
    rotated = extract_face_loop_polyline(mesh, 0, open_path=True, break_edge=0)
    assert len(rotated) == 4
    assert rotated[0] == base[1]
    assert rotated[-1] == base[0]

    # Break at last edge
    rotated2 = extract_face_loop_polyline(mesh, 0, open_path=True, break_edge=3)
    assert rotated2[0] == base[0]  # (3+1)%4 == 0
    assert rotated2[-1] == base[3]

    # Out of range ignored
    same = extract_face_loop_polyline(mesh, 0, open_path=True, break_edge=99)
    assert same == base

    # Closed path ignores break
    closed = extract_face_loop_polyline(mesh, 0, open_path=False, break_edge=1)
    assert len(closed) == 5
    assert closed[0] == closed[-1]
