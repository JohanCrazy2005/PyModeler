"""Tests for deeper joinery context inference (material + edge length)."""

from __future__ import annotations

from pymodeler.core.joinery import (
    create_default_joinery_rules,
    estimate_edge_length,
    infer_material_category,
    infer_joinery_context,
)
from pymodeler.core.mesh import Mesh
from pymodeler.core.material import MaterialStore


def test_estimate_edge_length():
    verts = [[0, 0, 0], [100, 0, 0], [100, 50, 0], [0, 50, 0]]
    faces = [[0, 1, 2, 3]]
    mesh = Mesh(vertices=verts, faces=faces, name="Rect")
    # edges (0,1) = 100 and (1,2) = 50
    length = estimate_edge_length(mesh, [(0, 1), (1, 2)])
    assert abs(length - 150.0) < 1e-6
    assert estimate_edge_length(mesh, None) == 0.0
    assert estimate_edge_length(None, [(0, 1)]) == 0.0


def test_infer_material_category_from_part():
    class FakePart:
        material = {"category": "wood", "thickness": 18.0}

    assert infer_material_category(part=FakePart()) == "wood"


def test_infer_material_category_from_store():
    store = MaterialStore()
    store.add("Birch", category="wood", thickness=18.0)

    class FakePart:
        material = "Birch"

    assert infer_material_category(part=FakePart(), material_store=store) == "wood"


def test_infer_material_category_from_scene_object():
    class FakeObj:
        metadata = {"material_category": "composite"}

    assert infer_material_category(scene_object=FakeObj()) == "composite"


def test_infer_joinery_context_panel():
    verts = [
        [0, 0, 0], [200, 0, 0], [200, 100, 0], [0, 100, 0],
        [0, 0, 18], [200, 0, 18], [200, 100, 18], [0, 100, 18],
    ]
    faces = [
        [0, 1, 2, 3], [4, 5, 6, 7],
        [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
    ]
    mesh = Mesh(vertices=verts, faces=faces, name="Panel")

    class FakePart:
        material = {"category": "wood"}

    ctx = infer_joinery_context(
        mesh=mesh,
        face_indices=[0, 1],
        edge_indices=[(0, 1), (1, 2)],
        part=FakePart(),
    )
    assert abs(ctx["thickness"] - 18.0) < 1e-6
    assert ctx["material_category"] == "wood"
    assert ctx["edge_length"] > 0
    assert ctx["source"] == "faces"


def test_suggest_ranks_by_edge_length_spacing():
    """Rules that fit more fasteners on a given edge length rank higher."""
    rules = create_default_joinery_rules()
    # Short edge: only rules with small spacing / edge_distance should survive
    short = rules.suggest(thickness=18.0, edge_length=80.0, limit=10)
    # Longer edge should allow more rules and rank those that place more fasteners higher
    long_ = rules.suggest(thickness=18.0, edge_length=400.0, limit=10)
    assert len(short) <= len(long_)
    # On a long edge the top suggestion should place several fasteners
    if long_:
        top = long_[0]
        positions = rules.suggest_fastener_positions(400.0, rule=top)
        assert len(positions) >= 2
    # Very short edge filters out everything that needs spacing
    tiny = rules.suggest(thickness=18.0, edge_length=30.0, limit=10)
    for r in tiny:
        # Either no spacing requirement or it still fits
        if r.get("spacing"):
            pos = rules.suggest_fastener_positions(30.0, rule=r)
            assert len(pos) >= 1
