"""Tests for the faceted STEP export stub."""

from pathlib import Path

from pymodeler.core.mesh import Mesh
from pymodeler.io.step import export_mesh_to_step, export_mesh_to_step_str, choose_mesh_for_step_export


def _cube_mesh() -> Mesh:
    """Simple axis-aligned unit cube (12 triangles)."""
    verts = [
        [0, 0, 0],
        [1, 0, 0],
        [1, 1, 0],
        [0, 1, 0],
        [0, 0, 1],
        [1, 0, 1],
        [1, 1, 1],
        [0, 1, 1],
    ]
    # Two triangles per face
    faces = [
        [0, 1, 2], [0, 2, 3],  # bottom
        [4, 6, 5], [4, 7, 6],  # top
        [0, 4, 5], [0, 5, 1],  # front
        [1, 5, 6], [1, 6, 2],  # right
        [2, 6, 7], [2, 7, 3],  # back
        [3, 7, 4], [3, 4, 0],  # left
    ]
    return Mesh(vertices=verts, faces=faces, name="TestCube")


def test_export_mesh_to_step_writes_valid_header(tmp_path: Path):
    mesh = _cube_mesh()
    out = tmp_path / "cube.stp"
    export_mesh_to_step(mesh, out)

    text = out.read_text(encoding="utf-8")
    assert text.startswith("ISO-10303-21;")
    assert "END-ISO-10303-21;" in text
    assert "FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));" in text
    assert "Units: millimeters" in text
    assert "SI_UNIT(.MILLI.,.METRE.)" in text
    assert "GEOMETRIC_REPRESENTATION_CONTEXT" in text
    assert "CARTESIAN_POINT" in text
    assert "FACE" in text
    assert "EDGE_LOOP" in text
    assert "EDGE_CURVE" in text
    assert "ORIENTED_EDGE" in text
    assert "LINE" in text
    assert "MANIFOLD_SOLID_BREP" in text
    # 8 vertices
    assert text.count("CARTESIAN_POINT") == 8
    # 12 triangular faces
    assert text.count("FACE(") >= 12
    # Shared edges: cube has 18 unique edges (12 faces * 3 / 2)
    assert text.count("EDGE_CURVE") == 18
    # Each face still has 3 ORIENTED_EDGE references
    assert text.count("ORIENTED_EDGE") == 36


def test_export_mesh_to_step_str_matches_file(tmp_path: Path):
    mesh = _cube_mesh()
    content = export_mesh_to_step_str(mesh)
    assert content.startswith("ISO-10303-21;")
    assert "Units: millimeters" in content
    assert "SI_UNIT(.MILLI.,.METRE.)" in content
    assert content.count("CARTESIAN_POINT") == 8
    assert "EDGE_LOOP" in content
    assert "EDGE_CURVE" in content

    out = tmp_path / "cube.stp"
    export_mesh_to_step(mesh, out)
    file_text = out.read_text(encoding="utf-8")
    # Timestamps differ by a fraction of a second, so compare structure only
    assert file_text.startswith("ISO-10303-21;")
    assert "CARTESIAN_POINT" in file_text
    assert content.count("FACE(") == file_text.count("FACE(")


def test_export_empty_mesh_does_not_crash(tmp_path: Path):
    # Mesh schema requires non-empty faces, so use a minimal triangle.
    mesh = Mesh(
        vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
        faces=[[0, 1, 2]],
        name="Minimal",
    )
    out = tmp_path / "minimal.stp"
    export_mesh_to_step(mesh, out)
    text = out.read_text(encoding="utf-8")
    assert text.startswith("ISO-10303-21;")
    assert "CARTESIAN_POINT" in text
    assert "Units: millimeters" in text
    assert "SI_UNIT(.MILLI.,.METRE.)" in text

    # String helper also works
    s = export_mesh_to_step_str(mesh)
    assert "CARTESIAN_POINT" in s


def test_choose_mesh_prefers_part_body():
    part_body = _cube_mesh()
    part_body.name = "PartBody"
    viewport = Mesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], name="Viewport")
    fallback = Mesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], name="Fallback")

    mesh, label = choose_mesh_for_step_export(part_body, viewport, fallback)
    assert mesh is part_body
    assert "part body" in label
    assert "PartBody" in label


def test_choose_mesh_falls_back_to_viewport():
    viewport = _cube_mesh()
    viewport.name = "Active"
    fallback = Mesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], name="Fallback")

    mesh, label = choose_mesh_for_step_export(None, viewport, fallback)
    assert mesh is viewport
    assert "active mesh" in label


def test_choose_mesh_uses_fallback_when_nothing_else():
    fallback = _cube_mesh()
    fallback.name = "Sample"

    mesh, label = choose_mesh_for_step_export(None, None, fallback)
    assert mesh is fallback
    assert label == "sample cube"
