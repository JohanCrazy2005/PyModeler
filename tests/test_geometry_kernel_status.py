"""Tests for geometry kernel status reporter."""

from pymodeler.core.boolean import get_geometry_kernel_status, preferred_boolean_engine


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
    assert "preferred_engine" in status
    assert "engine_preference_order" in status
    assert status["engine_preference_order"][0] == "trueform"
    assert isinstance(status["trimesh"], bool)
    assert isinstance(status["manifold3d"], bool)
    assert isinstance(status["cadquery"], bool)
    assert isinstance(status["trueform"], bool)


def test_status_notes_mention_strategy():
    status = get_geometry_kernel_status()
    notes = status["notes"].lower()
    assert "mesh" in notes or "manifold" in notes or "trueform" in notes


def test_preferred_engine_matches_status():
    """preferred_boolean_engine() agrees with status preferred_engine key."""
    status = get_geometry_kernel_status()
    pref = preferred_boolean_engine()
    if status["trueform"]:
        assert pref == "trueform"
        assert status["preferred_engine"] == "trueform"
    elif status["manifold3d"]:
        assert pref == "manifold"
        assert status["preferred_engine"] == "manifold"
    elif status["trimesh"]:
        assert pref is None
        assert status["preferred_engine"] == "trimesh-default"
    else:
        assert pref is None
        assert status["preferred_engine"] is None
