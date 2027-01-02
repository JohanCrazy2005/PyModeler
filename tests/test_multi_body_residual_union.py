"""Tests for multi-body residual overlay and machined-mesh union polish."""

import pytest

from pymodeler.core.mesh import Mesh, create_cube
from pymodeler.core.toolpath import (
    create_stock_box,
    prepare_multi_body_residual_overlay,
    union_machined_meshes,
)


def test_union_machined_meshes_single():
    m = create_cube(size=2.0, name="Only")
    unioned, method = union_machined_meshes([m])
    assert method == "single"
    assert unioned is m


def test_union_machined_meshes_empty():
    unioned, method = union_machined_meshes([])
    assert method == "empty"
    assert isinstance(unioned, Mesh)


def test_union_machined_meshes_two_disjoint():
    m1 = create_cube(size=2.0, name="A")
    m2 = create_cube(size=2.0, name="B")
    m2.vertices = [[v[0] + 10.0, v[1] + 10.0, v[2]] for v in m2.vertices]
    unioned, method = union_machined_meshes([m1, m2])
    assert method in ("boolean_union", "sequential_join", "concat_fallback")
    assert isinstance(unioned, Mesh)
    assert len(unioned.vertices) > 0
    unioned.validate()


def test_prepare_multi_body_residual_overlay_reports_union_method():
    stock = create_stock_box(width=30.0, height=30.0, depth=12.0, name="Stock")
    m1 = create_cube(size=4.0, name="PocketA")
    m1.vertices = [[v[0] + 5.0, v[1] + 5.0, v[2]] for v in m1.vertices]
    m2 = create_cube(size=4.0, name="PocketB")
    m2.vertices = [[v[0] + 18.0, v[1] + 18.0, v[2]] for v in m2.vertices]

    overlay = prepare_multi_body_residual_overlay(stock, [m1, m2])
    assert overlay["machined_count"] == 2
    assert "union_method" in overlay
    assert overlay["union_method"] in ("boolean_union", "sequential_join", "concat_fallback", "single", "empty")
    assert "union=" in overlay.get("notes", "")
    assert overlay["volume"] >= 0.0
    assert overlay["method"].endswith(overlay["union_method"]) or overlay["union_method"] in overlay["method"]


def test_prepare_multi_body_residual_overlay_threshold():
    stock = create_stock_box(width=10.0, height=10.0, depth=5.0)
    m = create_cube(size=1.0, name="Tiny")
    overlay = prepare_multi_body_residual_overlay(stock, [m], threshold=10000.0)
    assert overlay.get("filtered") is True
    assert overlay["volume"] == 0.0
    assert overlay["mesh"] is None
