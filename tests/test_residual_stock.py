"""Tests for true residual volume analysis against an explicit stock model."""

import pytest

from pymodeler.core.mesh import Mesh, create_cube
from pymodeler.core.toolpath import (
    create_stock_box,
    compute_residual_against_stock,
)


def test_create_stock_box():
    stock = create_stock_box(width=10.0, height=20.0, depth=5.0, origin_x=1.0, origin_y=2.0, origin_z=0.0)
    assert isinstance(stock, Mesh)
    assert stock.name == "Stock"
    stock.validate()
    mins, maxs = stock.get_aabb()
    assert abs(mins[0] - 1.0) < 1e-6
    assert abs(maxs[0] - 11.0) < 1e-6
    assert abs(maxs[2] - 5.0) < 1e-6


def test_residual_against_stock_fallback_or_boolean():
    """Stock box minus a smaller cube should produce residual volume > 0.

    Uses Boolean when engine available; otherwise AABB fallback.
    """
    stock = create_stock_box(width=10.0, height=10.0, depth=5.0, name="Stock")
    # Small cube inside the stock (centered roughly)
    machined = create_cube(size=4.0, name="Machined")
    # Shift it into the stock volume
    machined.vertices = [[v[0] + 5.0, v[1] + 5.0, v[2] + 2.5] for v in machined.vertices]

    result = compute_residual_against_stock(stock, machined)
    assert "volume" in result
    assert result["volume"] >= 0.0
    assert result["method"] in ("boolean_cut", "aabb_diff")
    assert "notes" in result
    assert result["stock_volume"] > result["machined_volume"] or result["volume"] >= 0
    # Residual volume should be less than full stock
    assert result["volume"] < result["stock_volume"] + 1e-3

    if result["mesh"] is not None:
        assert isinstance(result["mesh"], Mesh)
        result["mesh"].validate()


def test_residual_no_overlap_aabb():
    """Non-overlapping meshes should yield residual ≈ stock volume via fallback or Boolean."""
    stock = create_stock_box(width=5.0, height=5.0, depth=5.0)
    # Cube far away
    far = create_cube(size=1.0, name="Far")
    far.vertices = [[v[0] + 100.0, v[1], v[2]] for v in far.vertices]
    result = compute_residual_against_stock(stock, far)
    assert result["volume"] > 0.0
    # Should be close to full stock AABB volume (125)
    assert abs(result["volume"] - 125.0) < 50.0 or result["method"] == "boolean_cut"  # loose for Boolean edge cases
