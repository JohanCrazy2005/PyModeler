"""Tests for Sheet Metal B-Rep status exposure (UI helper + core)."""
import pytest

from pymodeler.core.sheet_metal_brep import (
    get_brep_status,
    build_folded_linear_chain_sweep,
    is_cadquery_available,
)


def test_brep_status_has_expected_keys():
    status = get_brep_status()
    assert "cadquery_available" in status
    assert isinstance(status["cadquery_available"], bool)
    assert "capabilities" in status
    assert len(status["capabilities"]) >= 3
    assert any("flat length" in c.lower() for c in status["capabilities"])


def test_sample_sweep_always_safe():
    res = build_folded_linear_chain_sweep(
        [50.0, 40.0], [90.0], 1.5, 1.5, 0.33, width=30.0
    )
    assert res["flat_length"] > 90.0  # includes bend allowance
    assert res["expected_volume"] > 0
    assert "swept" in res
    assert "error" in res
    # never raises
    if is_cadquery_available():
        # may or may not succeed depending on CadQuery version
        assert res["swept"] is True or res.get("error") is not None
    else:
        assert res["swept"] is False


def test_status_and_sample_consistent():
    status = get_brep_status()
    sample = build_folded_linear_chain_sweep([100.0], [], 2.0, 1.0, 0.4, width=40.0)
    assert sample["cadquery_available"] == status["cadquery_available"]
    assert sample["expected_volume"] == pytest.approx(2.0 * 40.0 * 100.0)
