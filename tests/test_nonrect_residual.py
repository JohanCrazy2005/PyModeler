"""Tests for non-rectangular residual mesh (profile offset + Boolean)."""
import pytest

from pymodeler.core.toolpath import compute_nonrect_residual_mesh


def test_nonrect_residual_basic():
    # Simple square profile
    profile = [[0.0, 0.0], [100.0, 0.0], [100.0, 80.0], [0.0, 80.0]]
    result = compute_nonrect_residual_mesh(
        profile_points=profile,
        depth=10.0,
        previous_tool_diameter=12.0,
        current_tool_diameter=6.0,
    )
    assert result["method"] in ("pure_offset_prisms", "boolean_stock_minus_swept")
    assert result["mesh"] is not None
    assert len(result["mesh"].faces) > 0
    assert len(result["offset_profile"]) == 4
    assert "profile offset" in result["notes"].lower() or "residual" in result["notes"].lower()
    assert result["residual_area"] > 0


def test_nonrect_residual_no_previous_tool():
    profile = [[0, 0], [50, 0], [50, 50], [0, 50]]
    result = compute_nonrect_residual_mesh(profile, 5.0, 0.0)
    assert result["mesh"] is None
    assert result["method"] == "none"


def test_nonrect_residual_invalid_profile():
    result = compute_nonrect_residual_mesh([[0, 0], [1, 1]], 5.0, 10.0)
    assert result["mesh"] is None
    assert "at least 3" in result["notes"]


def test_nonrect_residual_triangle():
    # Non-rectangular (triangle)
    profile = [[0.0, 0.0], [60.0, 0.0], [30.0, 50.0]]
    result = compute_nonrect_residual_mesh(profile, 8.0, 10.0, 4.0)
    assert result["mesh"] is not None
    assert result["method"].startswith("pure") or result["method"].startswith("boolean")
    assert len(result["offset_profile"]) == 3
    # Offset should be smaller than original bounding box
    oxs = [p[0] for p in result["offset_profile"]]
    oys = [p[1] for p in result["offset_profile"]]
    assert max(oxs) - min(oxs) < 60.0
    assert max(oys) - min(oys) < 50.0
