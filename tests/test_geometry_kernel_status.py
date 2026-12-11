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


def test_status_notes_mention_strategy():
    status = get_geometry_kernel_status()
    assert "mesh" in status["notes"].lower() or "manifold" in status["notes"].lower()
