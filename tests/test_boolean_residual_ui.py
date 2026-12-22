"""Tests for deeper Boolean residual UI helpers (stock model picker)."""

import pytest

from pymodeler.core.mesh import Mesh, create_cube
from pymodeler.core.toolpath import (
    create_stock_box,
    list_stock_mesh_candidates,
    prepare_boolean_residual_overlay,
    compute_residual_against_stock,
)


def test_list_stock_candidates_prefers_named():
    stock = create_stock_box(10, 10, 5, name="MyStock")
    other = create_cube(size=2.0, name="Part")
    # Simulate SceneObject-like
    class FakeObj:
        def __init__(self, m, n):
            self.mesh = m
            self.name = n
    objs = [FakeObj(other, "PartBody"), FakeObj(stock, "StockBox")]
    cands = list_stock_mesh_candidates(objs)
    assert len(cands) == 2
    assert "stock" in cands[0]["name"].lower()
    assert cands[0]["mesh"] is stock


def test_list_stock_candidates_empty():
    assert list_stock_mesh_candidates([]) == []
    assert list_stock_mesh_candidates([object()]) == []


def test_prepare_boolean_residual_overlay():
    stock = create_stock_box(width=20.0, height=20.0, depth=10.0)
    # Small machined cube inside
    machined = create_cube(size=5.0, name="Pocket")
    # Center it roughly
    machined.vertices = [[v[0] + 7.5, v[1] + 7.5, v[2]] for v in machined.vertices]
    overlay = prepare_boolean_residual_overlay(stock, machined)
    assert overlay["volume"] > 0.0
    assert overlay["method"] in ("boolean_cut", "aabb_diff")
    assert overlay["residual_alpha"] == 0.35
    assert overlay["residual_color"][0] > 0.9  # orange-ish
    if overlay["mesh"] is not None:
        overlay["mesh"].validate()
        assert len(overlay["mesh"].faces) > 0


def test_prepare_overlay_matches_direct():
    stock = create_stock_box(15, 10, 8)
    machined = create_cube(4.0)
    direct = compute_residual_against_stock(stock, machined)
    overlay = prepare_boolean_residual_overlay(stock, machined)
    assert abs(overlay["volume"] - direct["volume"]) < 1e-3
    assert overlay["method"] == direct["method"]
