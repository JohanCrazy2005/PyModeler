"""Tests for the optional CadQuery sheet-metal B-Rep bridge stub."""

from pymodeler.core.sheet_metal_brep import get_cadquery_status, unfold_simple_plate_stub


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
