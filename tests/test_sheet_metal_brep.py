"""Tests for the optional CadQuery sheet-metal B-Rep bridge stub."""

from pymodeler.core.sheet_metal_brep import (
    get_cadquery_status,
    unfold_simple_plate_stub,
    unfold_linear_chain,
)
from pymodeler.core.sheet_metal import compute_flat_length


def test_get_cadquery_status_returns_dict():
    status = get_cadquery_status()
    assert isinstance(status, dict)
    assert "available" in status
    assert isinstance(status["available"], bool)
    assert "note" in status


def test_unfold_stub_never_raises():
    result = unfold_simple_plate_stub(length=40.0, width=20.0, thickness=1.0)
    assert isinstance(result, dict)
    assert "available" in result
    assert "success" in result or "note" in result
    # When CadQuery is missing (normal CI) it must report unavailable and provide fallback guidance
    if not result.get("available"):
        assert result.get("success") is False or result.get("fallback")
        assert "CadQuery" in result.get("note", "")
    else:
        # If somehow present, volume should be positive
        assert result.get("volume", 0) > 0


def test_unfold_linear_chain_flat_length():
    flanges = [50.0, 40.0, 30.0]
    angles = [90.0, 45.0]
    thickness = 1.5
    radius = 1.5
    k = 0.33
    expected = compute_flat_length(flanges, angles, thickness, radius, k)

    result = unfold_linear_chain(
        flange_lengths=flanges,
        bend_angles_deg=angles,
        thickness=thickness,
        radius=radius,
        k_factor=k,
        width=25.0,
    )
    assert isinstance(result, dict)
    assert result.get("success") is True
    assert result.get("flat_length") is not None
    assert abs(result["flat_length"] - expected) < 1e-6
    # Volume only when CadQuery is present
    if result.get("available"):
        assert result.get("volume", 0) > 0
    else:
        assert result.get("volume") is None
        assert "CadQuery" in result.get("note", "") or "flat length" in result.get("note", "").lower()


def test_build_folded_linear_chain_approximation():
    from pymodeler.core.sheet_metal_brep import build_folded_linear_chain_approximation

    flanges = [50.0, 40.0]
    angles = [90.0]
    thickness = 1.5
    radius = 1.5
    k = 0.33
    expected = compute_flat_length(flanges, angles, thickness, radius, k)

    result = build_folded_linear_chain_approximation(
        flange_lengths=flanges,
        bend_angles_deg=angles,
        thickness=thickness,
        radius=radius,
        k_factor=k,
        width=25.0,
    )
    assert isinstance(result, dict)
    assert result.get("success") is True
    assert result.get("flat_length") is not None
    assert abs(result["flat_length"] - expected) < 1e-6
    assert result.get("approximation") is True
    assert "api_needed" in result
    if result.get("available"):
        assert result.get("volume", 0) > 0
    else:
        assert result.get("volume") is None
        assert "CadQuery" in result.get("note", "")


def test_build_folded_linear_chain_sweep():
    from pymodeler.core.sheet_metal_brep import build_folded_linear_chain_sweep

    flanges = [50.0, 40.0]
    angles = [90.0]
    thickness = 1.5
    radius = 1.5
    k = 0.33
    expected = compute_flat_length(flanges, angles, thickness, radius, k)

    result = build_folded_linear_chain_sweep(
        flange_lengths=flanges,
        bend_angles_deg=angles,
        thickness=thickness,
        radius=radius,
        k_factor=k,
        width=25.0,
    )
    assert isinstance(result, dict)
    assert result.get("flat_length") is not None
    assert abs(result["flat_length"] - expected) < 1e-6
    assert result.get("approximation") is False
    # Success is True even without CadQuery (length is valid)
    assert result.get("success") is True or result.get("available") is True
    if result.get("available") and result.get("swept"):
        assert result.get("volume", 0) > 0
    else:
        assert result.get("volume") is None
        assert "CadQuery" in result.get("note", "") or "sweep" in result.get("note", "").lower()
