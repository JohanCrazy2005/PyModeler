"""Tests for geometry kernel status reporter."""

from pymodeler.core.boolean import get_geometry_kernel_status


def test_status_returns_dict():
    status = get_geometry_kernel_status()
    assert isinstance(status, dict)
    assert status["core"] == "mesh"
    assert "trimesh" in status
    assert "manifold3d" in status
    assert "trueform" in status
    assert "cadquery" in status
    assert "recommended_action" in status
    assert "notes" in status
    # At least the keys exist; presence of optional libs depends on environment
    assert isinstance(status["trimesh"], bool)
    assert isinstance(status["manifold3d"], bool)
    assert isinstance(status["cadquery"], bool)


def test_status_prefers_trueform_when_present():
    """When trueform is importable the recommended action should mention it."""
    status = get_geometry_kernel_status()
    if status.get("trueform"):
        assert "trueform" in status["recommended_action"].lower()
    elif status.get("manifold3d"):
        assert "manifold" in status["recommended_action"].lower()
