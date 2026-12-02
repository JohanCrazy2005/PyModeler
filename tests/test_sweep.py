"""Tests for SweepFeature."""
import pytest
from pymodeler.core import SweepFeature, Sketch, create_rectangle_sketch, FeatureHistory
from pymodeler.core.mesh import Mesh


def test_sweep_schema_and_construction():
    sketch = create_rectangle_sketch(width=10, height=5, name="prof")
    feat = SweepFeature(sketch_id=sketch.id, distance=20.0, direction=[0, 0, 1], name="TestSweep")
    assert feat.type == "sweep"
    assert feat.sketch_id == sketch.id
    data = feat.to_dict()
    assert data["type"] == "sweep"
    assert data["distance"] == 20.0
    assert data["path_type"] == "polyline"
    # Round-trip
    feat2 = SweepFeature.from_dict(data)
    assert feat2.id == feat.id
    assert feat2.distance == 20.0


def test_sweep_generate_mesh_straight():
    sketch = create_rectangle_sketch(width=10, height=5)
    feat = SweepFeature(sketch_id=sketch.id, distance=15.0)
    mesh = feat.generate_mesh(sketch)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) >= 8  # at least bottom + top for rectangle
    assert len(mesh.faces) >= 4
    # Vertices should span the distance in Z
    zs = [v[2] for v in mesh.vertices]
    assert max(zs) - min(zs) == pytest.approx(15.0, abs=1e-6)


def test_sweep_polyline_path():
    sketch = create_rectangle_sketch(width=4, height=4)
    path = [[0, 0, 0], [0, 0, 10], [5, 0, 10]]
    feat = SweepFeature(sketch_id=sketch.id, path_points=path)
    mesh = feat.generate_mesh(sketch)
    assert len(mesh.vertices) == 4 * 3  # 4 points * 3 stations
    assert len(mesh.faces) > 0


def test_sweep_arc_path():
    sketch = create_rectangle_sketch(width=2, height=2)
    feat = SweepFeature(
        sketch_id=sketch.id,
        path_type="arc",
        arc_center=[0, 0, 0],
        arc_radius=10.0,
        arc_start_angle=0.0,
        arc_sweep_angle=90.0,
        arc_segments=8,
        name="ArcSweep",
    )
    data = feat.to_dict()
    assert data["path_type"] == "arc"
    assert data["arc_radius"] == 10.0
    mesh = feat.generate_mesh(sketch)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == 4 * 9  # 4 pts * (8+1) stations
    # Should roughly span the arc (radius ~10)
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    assert max(abs(x) for x in xs) > 5
    assert max(abs(y) for y in ys) > 5


def test_sweep_with_twist():
    sketch = create_rectangle_sketch(width=4, height=2)
    feat = SweepFeature(sketch_id=sketch.id, distance=10.0, twist=90.0)
    mesh = feat.generate_mesh(sketch)
    assert len(mesh.vertices) >= 8
    # With twist the end profile is rotated; just ensure mesh is valid and non-degenerate
    assert len(mesh.faces) > 4


def test_sweep_in_history():
    sketch = create_rectangle_sketch(width=8, height=8)
    hist = FeatureHistory()
    feat = SweepFeature(sketch_id=sketch.id, distance=5.0)
    hist.add(feat.to_dict())
    meshes = hist.recompute_meshes({sketch.id: sketch})
    assert feat.id in meshes
    assert len(meshes[feat.id].vertices) > 0


def test_sweep_spline_path():
    sketch = create_rectangle_sketch(width=3, height=3)
    # Control points for a gentle S-curve-ish spline
    controls = [
        [0.0, 0.0, 0.0],
        [5.0, 2.0, 5.0],
        [10.0, -1.0, 12.0],
        [15.0, 0.0, 20.0],
    ]
    feat = SweepFeature(
        sketch_id=sketch.id,
        path_type="spline",
        path_points=controls,
        spline_segments=16,
        name="SplineSweep",
    )
    data = feat.to_dict()
    assert data["path_type"] == "spline"
    assert data["spline_segments"] == 16
    # Round-trip
    feat2 = SweepFeature.from_dict(data)
    assert feat2.path_type == "spline"
    mesh = feat.generate_mesh(sketch)
    assert isinstance(mesh, Mesh)
    # 4 profile points * (16+1) stations
    assert len(mesh.vertices) == 4 * 17
    # Path should roughly reach the last control point
    zs = [v[2] for v in mesh.vertices]
    assert max(zs) > 15.0
    xs = [v[0] for v in mesh.vertices]
    assert max(xs) > 10.0
