"""Tests for PatternFeature (linear and circular)."""
import pytest
from pymodeler.core import (
    PatternFeature,
    ExtrudeFeature,
    Sketch,
    create_rectangle_sketch,
    FeatureHistory,
)
from pymodeler.core.mesh import Mesh


def test_pattern_schema_and_construction():
    sketch = create_rectangle_sketch(width=10, height=5)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=5.0)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=3,
        spacing=15.0,
        direction=[1, 0, 0],
        name="TestPattern",
    )
    assert feat.type == "pattern"
    assert feat.pattern_type == "linear"
    data = feat.to_dict()
    assert data["type"] == "pattern"
    assert data["count"] == 3
    # Round-trip
    feat2 = PatternFeature.from_dict(data)
    assert feat2.id == feat.id
    assert feat2.spacing == 15.0


def test_linear_pattern_mesh():
    sketch = create_rectangle_sketch(width=4, height=4)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=2.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=3,
        spacing=10.0,
        direction=[1.0, 0.0, 0.0],
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    # Original + 2 copies
    assert len(mesh.vertices) == len(source.vertices) * 3
    assert len(mesh.faces) == len(source.faces) * 3
    # Check that instances are spaced along X
    xs = [v[0] for v in mesh.vertices]
    assert max(xs) - min(xs) > 15.0  # rough span


def test_circular_pattern_mesh():
    sketch = create_rectangle_sketch(width=2, height=2)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="circular",
        count=4,
        angle=360.0,
        axis_point=[0.0, 0.0, 0.0],
        axis_direction=[0.0, 0.0, 1.0],
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == len(source.vertices) * 4
    assert len(mesh.faces) == len(source.faces) * 4


def test_pattern_in_history():
    sketch = create_rectangle_sketch(width=5, height=5)
    hist = FeatureHistory()
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=3.0)
    hist.add(extrude.to_dict())
    pattern = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=2,
        spacing=8.0,
    )
    hist.add(pattern.to_dict())
    meshes = hist.recompute_meshes({sketch.id: sketch})
    assert extrude.id in meshes
    assert pattern.id in meshes
    assert len(meshes[pattern.id].vertices) == len(meshes[extrude.id].vertices) * 2


def test_pattern_suppress_linear():
    """Suppress list skips specified instances (0-based)."""
    sketch = create_rectangle_sketch(width=4, height=4)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=2.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=4,
        spacing=10.0,
        direction=[1.0, 0.0, 0.0],
        suppress=[1, 3],  # skip 2nd and 4th
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    # Original (0) + instance 2 only
    assert len(mesh.vertices) == len(source.vertices) * 2
    assert len(mesh.faces) == len(source.faces) * 2
    # Round-trip preserves suppress
    data = feat.to_dict()
    assert data["suppress"] == [1, 3]
    restored = PatternFeature.from_dict(data)
    assert restored.suppress == [1, 3]
    mesh2 = restored.generate_mesh(source)
    assert len(mesh2.vertices) == len(source.vertices) * 2


def test_pattern_suppress_circular():
    sketch = create_rectangle_sketch(width=2, height=2)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="circular",
        count=6,
        angle=360.0,
        suppress=[0, 2, 5],
    )
    mesh = feat.generate_mesh(source)
    assert len(mesh.vertices) == len(source.vertices) * 3  # 1,3,4 kept
    feat.validate()


def test_pattern_suppress_empty_or_none():
    sketch = create_rectangle_sketch(width=3, height=3)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="linear",
        count=3,
        suppress=[],
    )
    mesh = feat.generate_mesh(source)
    assert len(mesh.vertices) == len(source.vertices) * 3
    # Omitted suppress defaults to empty
    data = feat.to_dict()
    restored = PatternFeature.from_dict({k: v for k, v in data.items() if k != "suppress"})
    assert restored.suppress == []


def test_rectangular_pattern_mesh():
    """Two-direction rectangular pattern."""
    sketch = create_rectangle_sketch(width=4, height=4)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=2.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="rectangular",
        count=3,  # count_x
        spacing=10.0,
        direction=[1.0, 0.0, 0.0],
        count_y=2,
        spacing_y=15.0,
        direction_y=[0.0, 1.0, 0.0],
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    # 3 x 2 = 6 instances
    assert len(mesh.vertices) == len(source.vertices) * 6
    assert len(mesh.faces) == len(source.faces) * 6
    # Check span
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    assert max(xs) - min(xs) > 15.0
    assert max(ys) - min(ys) > 10.0
    # Round-trip
    data = feat.to_dict()
    assert data["pattern_type"] == "rectangular"
    assert data["count_y"] == 2
    restored = PatternFeature.from_dict(data)
    assert restored.count_y == 2
    mesh2 = restored.generate_mesh(source)
    assert len(mesh2.vertices) == len(source.vertices) * 6


def test_rectangular_pattern_suppress():
    """Suppress works on rectangular (row-major index)."""
    sketch = create_rectangle_sketch(width=3, height=3)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="rectangular",
        count=2,
        count_y=2,
        spacing=5.0,
        spacing_y=5.0,
        suppress=[1, 2],  # skip (0,1) and (1,0)
    )
    mesh = feat.generate_mesh(source)
    # 4 - 2 = 2 instances
    assert len(mesh.vertices) == len(source.vertices) * 2
    data = feat.to_dict()
    restored = PatternFeature.from_dict(data)
    mesh2 = restored.generate_mesh(source)
    assert len(mesh2.vertices) == len(source.vertices) * 2


def test_path_pattern_mesh():
    """Basic pattern-on-path places instances along a polyline."""
    sketch = create_rectangle_sketch(width=2, height=2)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    path = [[0.0, 0.0, 0.0], [20.0, 0.0, 0.0], [20.0, 15.0, 0.0]]
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="path",
        count=3,
        path_points=path,
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == len(source.vertices) * 3
    # Instances should span a noticeable distance
    xs = [v[0] for v in mesh.vertices]
    ys = [v[1] for v in mesh.vertices]
    assert max(xs) - min(xs) > 15.0
    assert max(ys) - min(ys) > 10.0
    # Round-trip
    data = feat.to_dict()
    assert data["pattern_type"] == "path"
    assert "path_points" in data
    restored = PatternFeature.from_dict(data)
    mesh2 = restored.generate_mesh(source)
    assert len(mesh2.vertices) == len(source.vertices) * 3


def test_path_pattern_orient_to_tangent():
    """Path pattern with orient_to_path aligns local +X of each instance to the path tangent."""
    sketch = create_rectangle_sketch(width=4, height=1)  # elongated in X
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    # Path that goes primarily in +Y
    path = [[0.0, 0.0, 0.0], [0.0, 20.0, 0.0], [5.0, 30.0, 0.0]]
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="path",
        count=2,
        path_points=path,
        orient_to_path=True,
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == len(source.vertices) * 2
    # Round-trip preserves the flag
    data = feat.to_dict()
    assert data.get("orient_to_path") is True
    restored = PatternFeature.from_dict(data)
    assert restored.orient_to_path is True
    # When orient_to_path=False, behavior falls back to pure translation
    feat_plain = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="path",
        count=2,
        path_points=path,
        orient_to_path=False,
    )
    mesh_plain = feat_plain.generate_mesh(source)
    assert len(mesh_plain.vertices) == len(source.vertices) * 2
    # Oriented mesh should differ from pure translation for a non-X-aligned path
    # (at least some vertices will have different Y/X relative layout)
    xs_o = sorted(v[0] for v in mesh.vertices)
    xs_p = sorted(v[0] for v in mesh_plain.vertices)
    # Not strictly equal because rotation mixes axes
    assert xs_o != xs_p or any(
        abs(a[1] - b[1]) > 0.1 for a, b in zip(mesh.vertices, mesh_plain.vertices)
    )


def test_path_pattern_closed():
    """Closed path pattern places instances evenly around a loop."""
    sketch = create_rectangle_sketch(width=2, height=2)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    # Square loop
    path = [[0.0, 0.0, 0.0], [20.0, 0.0, 0.0], [20.0, 20.0, 0.0], [0.0, 20.0, 0.0]]
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="path",
        count=4,
        path_points=path,
        closed=True,
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == len(source.vertices) * 4
    data = feat.to_dict()
    assert data.get("closed") is True
    restored = PatternFeature.from_dict(data)
    assert restored.closed is True
    mesh2 = restored.generate_mesh(source)
    assert len(mesh2.vertices) == len(source.vertices) * 4
    # Instances should be near the four corners (roughly)
    centers = []
    nverts = len(source.vertices)
    for i in range(4):
        vs = mesh.vertices[i * nverts:(i + 1) * nverts]
        cx = sum(v[0] for v in vs) / nverts
        cy = sum(v[1] for v in vs) / nverts
        centers.append((cx, cy))
    # Expect points near (0,0), (20,0), (20,20), (0,20)
    expected = [(0, 0), (20, 0), (20, 20), (0, 20)]
    for exp in expected:
        assert any(abs(c[0] - exp[0]) < 2.0 and abs(c[1] - exp[1]) < 2.0 for c in centers)


def test_path_pattern_spline():
    """Spline sampling produces a smooth path and round-trips."""
    sketch = create_rectangle_sketch(width=2, height=2)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    path = [[0.0, 0.0, 0.0], [10.0, 5.0, 0.0], [20.0, 0.0, 0.0], [30.0, -5.0, 0.0]]
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="path",
        count=5,
        path_points=path,
        path_sampling="spline",
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == len(source.vertices) * 5
    data = feat.to_dict()
    assert data.get("path_sampling") == "spline"
    restored = PatternFeature.from_dict(data)
    assert restored.path_sampling == "spline"
    mesh2 = restored.generate_mesh(source)
    assert len(mesh2.vertices) == len(source.vertices) * 5
    # Spline path should still span a reasonable distance
    xs = [v[0] for v in mesh.vertices]
    assert max(xs) - min(xs) > 20.0


def test_path_pattern_arc_segments():
    """Path pattern with mixed line + circular arc segments places instances along the curve."""
    sketch = create_rectangle_sketch(width=2, height=2)
    extrude = ExtrudeFeature(sketch_id=sketch.id, distance=1.0)
    source = extrude.generate_mesh(sketch)
    # Line along +X then 90° arc around center (10, 0, 0) from 0° to 90° (radius 10 → ends at (10,10,0))
    segments = [
        {
            "type": "line",
            "points": [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]],
        },
        {
            "type": "arc",
            "center": [10.0, 0.0, 0.0],
            "radius": 10.0,
            "start_angle": 0.0,
            "end_angle": 90.0,
            "normal": [0.0, 0.0, 1.0],
        },
    ]
    feat = PatternFeature(
        source_feature_id=extrude.id,
        pattern_type="path",
        count=4,
        path_segments=segments,
        orient_to_path=True,
    )
    mesh = feat.generate_mesh(source)
    assert isinstance(mesh, Mesh)
    assert len(mesh.vertices) == len(source.vertices) * 4
    # Round-trip
    data = feat.to_dict()
    assert "path_segments" in data
    assert len(data["path_segments"]) == 2
    restored = PatternFeature.from_dict(data)
    assert restored.path_segments is not None
    mesh2 = restored.generate_mesh(source)
    assert len(mesh2.vertices) == len(source.vertices) * 4
    # Instances should span both the line and the arc (noticeable Y displacement from the arc)
    ys = [v[1] for v in mesh.vertices]
    xs = [v[0] for v in mesh.vertices]
    assert max(xs) - min(xs) > 8.0
    assert max(ys) - min(ys) > 5.0
    # Schema validation passes
    feat.validate()
