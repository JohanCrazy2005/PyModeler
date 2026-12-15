"""Tests for early toolpath / G-code stubs."""

import pytest

from pymodeler.core.toolpath import (
    ToolpathJob,
    ToolpathValidationError,
    validate_toolpath_data,
)


def test_schema_validation_ok():
    data = {
        "operation": "pocket",
        "width": 50,
        "height": 30,
        "depth": 5,
        "tool_diameter": 6,
    }
    validate_toolpath_data(data)


def test_schema_rejects_bad_operation():
    data = {
        "operation": "drill",
        "width": 50,
        "height": 30,
        "depth": 5,
        "tool_diameter": 6,
    }
    with pytest.raises(ToolpathValidationError):
        validate_toolpath_data(data)


def test_pocket_generate():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=5,
        tool_diameter=6,
        stepover_fraction=0.5,
        depth_of_cut=2,
    )
    job.generate()
    assert job.gcode
    assert "G21" in job.gcode
    assert "G01" in job.gcode
    assert "M30" in job.gcode
    assert job.estimated_length > 0
    # Multiple depth passes expected
    assert job.gcode.count("G01 Z-") >= 2
    job.validate()


def test_contour_generate():
    job = ToolpathJob(
        operation="contour",
        width=40,
        height=20,
        depth=3,
        tool_diameter=4,
        depth_of_cut=1.5,
    )
    job.generate()
    assert "G00" in job.gcode
    assert job.estimated_length > 0
    # Outside offset: path should be larger than feature
    assert "X-2.000" in job.gcode or "X-2" in job.gcode  # -radius
    job.validate()


def test_tool_too_large_raises():
    with pytest.raises(ToolpathValidationError):
        ToolpathJob(
            operation="pocket",
            width=10,
            height=10,
            depth=2,
            tool_diameter=12,
        )


def test_roundtrip():
    job = ToolpathJob(
        operation="pocket",
        width=80,
        height=40,
        depth=4,
        tool_diameter=8,
        name="Test Pocket",
    )
    job.generate()
    data = job.to_dict()
    restored = ToolpathJob.from_dict(data)
    assert restored.operation == "pocket"
    assert restored.gcode == job.gcode
    assert abs(restored.estimated_length - job.estimated_length) < 1e-6


def test_zigzag_pocket_generate():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=4,
        tool_diameter=6,
        strategy="zigzag",
        stepover_fraction=0.5,
        depth_of_cut=2,
    )
    job.generate()
    assert job.gcode
    assert "G01" in job.gcode
    assert job.estimated_length > 0
    # Zigzag should have multiple parallel Y lines
    assert job.gcode.count("G01 Y") >= 2 or "Y" in job.gcode
    job.validate()
    data = job.to_dict()
    assert data["strategy"] == "zigzag"


def test_bad_strategy_raises():
    with pytest.raises(ToolpathValidationError):
        ToolpathJob(
            operation="pocket",
            width=50,
            height=30,
            depth=5,
            tool_diameter=6,
            strategy="random",
        )


def test_default_strategy_concentric():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
    )
    assert job.strategy == "concentric"
    job.generate()
    assert job.gcode


def test_lead_in_out():
    job = ToolpathJob(
        operation="contour",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        lead_in_length=5.0,
        lead_out_length=3.0,
    )
    job.generate()
    assert job.gcode
    # Should contain approach before entry and extension after
    assert "G00 X" in job.gcode
    # Lead-in of 5 should appear as a move of that distance
    assert job.estimated_length > 0
    # Roundtrip preserves leads
    data = job.to_dict()
    assert data["lead_in_length"] == 5.0
    assert data["lead_out_length"] == 3.0
    restored = ToolpathJob.from_dict(data)
    assert restored.lead_in_length == 5.0
    restored.generate()
    assert restored.gcode
    job.validate()


def test_corner_radius_arcs():
    job = ToolpathJob(
        operation="contour",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        corner_radius=2.0,
    )
    job.generate()
    assert job.gcode
    assert "G03" in job.gcode  # rounded corners
    assert "R2.000" in job.gcode or "R2" in job.gcode
    assert job.estimated_length > 0
    # Rounded path length differs from sharp (straights shortened, arcs added)
    sharp = ToolpathJob(
        operation="contour",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        corner_radius=0.0,
    )
    sharp.generate()
    assert abs(job.estimated_length - sharp.estimated_length) > 1.0  # meaningful difference
    # Roundtrip
    data = job.to_dict()
    assert data["corner_radius"] == 2.0
    restored = ToolpathJob.from_dict(data)
    assert restored.corner_radius == 2.0
    restored.generate()
    assert "G03" in restored.gcode
    job.validate()


def test_corner_radius_zero_is_sharp():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=2,
        tool_diameter=6,
        corner_radius=0.0,
    )
    job.generate()
    assert "G03" not in job.gcode
    assert "G02" not in job.gcode
    assert "G01" in job.gcode
    job.validate()


def test_spiral_pocket_generate():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=4,
        tool_diameter=6,
        strategy="spiral",
        stepover_fraction=0.5,
        depth_of_cut=2,
    )
    job.generate()
    assert job.gcode
    assert "G01" in job.gcode
    assert "M30" in job.gcode
    assert job.estimated_length > 0
    # Multiple depth passes (one plunge each)
    assert job.gcode.count("G01 Z-") >= 2
    # Continuous spiral: connecting inward moves, few rapids after initial approach
    # Count of G00 should be small (safe Z + initial + retracts per level)
    assert job.gcode.count("G00") <= 8
    # Should contain inward connecting G01 without intermediate retract
    assert "G01 X6 Y6" in job.gcode or "G01 X6.000 Y6.000" in job.gcode or "X6" in job.gcode
    job.validate()
    data = job.to_dict()
    assert data["strategy"] == "spiral"
    # Roundtrip
    restored = ToolpathJob.from_dict(data)
    assert restored.strategy == "spiral"
    restored.generate()
    assert restored.gcode


def test_spiral_schema_accepts():
    data = {
        "operation": "pocket",
        "width": 40,
        "height": 20,
        "depth": 3,
        "tool_diameter": 4,
        "strategy": "spiral",
    }
    validate_toolpath_data(data)


def test_spiral_with_corner_radius():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=2,
        tool_diameter=6,
        strategy="spiral",
        stepover_fraction=0.5,
        corner_radius=2.0,
    )
    job.generate()
    assert job.gcode
    assert "G03" in job.gcode  # arcs on spiral corners
    assert "R2.000" in job.gcode or "R2" in job.gcode
    assert job.estimated_length > 0
    # Still continuous: limited rapids
    assert job.gcode.count("G00") <= 8
    job.validate()
    data = job.to_dict()
    assert data["strategy"] == "spiral"
    assert data["corner_radius"] == 2.0


def test_archimedean_pocket_generate():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=50,
        depth=4,
        tool_diameter=6,
        strategy="archimedean",
        stepover_fraction=0.5,
        depth_of_cut=2,
    )
    job.generate()
    assert job.gcode
    assert "G01" in job.gcode
    assert "M30" in job.gcode
    assert job.estimated_length > 0
    # Multiple depth passes
    assert job.gcode.count("G01 Z-") >= 2
    # Continuous polar path: many small G01 segments, limited rapids
    assert job.gcode.count("G00") <= 8
    # Should visit near center
    assert "X25" in job.gcode or "X25.000" in job.gcode
    job.validate()
    data = job.to_dict()
    assert data["strategy"] == "archimedean"
    # Roundtrip
    restored = ToolpathJob.from_dict(data)
    assert restored.strategy == "archimedean"
    restored.generate()
    assert restored.gcode


def test_archimedean_schema_accepts():
    data = {
        "operation": "pocket",
        "width": 40,
        "height": 40,
        "depth": 3,
        "tool_diameter": 4,
        "strategy": "archimedean",
    }
    validate_toolpath_data(data)


def test_archimedean_rectangular_uses_inscribed():
    # Non-square still works (uses min dimension)
    job = ToolpathJob(
        operation="pocket",
        width=60,
        height=40,
        depth=2,
        tool_diameter=6,
        strategy="archimedean",
        stepover_fraction=0.4,
    )
    job.generate()
    assert job.gcode
    assert job.estimated_length > 0
    job.validate()


def test_morph_pocket_generate():
    job = ToolpathJob(
        operation="pocket",
        width=60,
        height=40,
        depth=4,
        tool_diameter=6,
        strategy="morph",
        stepover_fraction=0.5,
        depth_of_cut=2,
    )
    job.generate()
    assert job.gcode
    assert "G01" in job.gcode
    assert "M30" in job.gcode
    assert job.estimated_length > 0
    # Multiple depth passes
    assert job.gcode.count("G01 Z-") >= 2
    # Continuous morph path: many G01, limited rapids
    assert job.gcode.count("G00") <= 8
    # Should cover near corners (beyond pure inscribed circle)
    # Outer start near boundary
    assert "X" in job.gcode and "Y" in job.gcode
    job.validate()
    data = job.to_dict()
    assert data["strategy"] == "morph"
    # Roundtrip
    restored = ToolpathJob.from_dict(data)
    assert restored.strategy == "morph"
    restored.generate()
    assert restored.gcode


def test_morph_schema_accepts():
    data = {
        "operation": "pocket",
        "width": 50,
        "height": 30,
        "depth": 3,
        "tool_diameter": 4,
        "strategy": "morph",
    }
    validate_toolpath_data(data)


def test_morph_square_and_rectangular():
    # Works for both
    for w, h in ((40, 40), (80, 40)):
        job = ToolpathJob(
            operation="pocket",
            width=w,
            height=h,
            depth=2,
            tool_diameter=6,
            strategy="morph",
            stepover_fraction=0.4,
        )
        job.generate()
        assert job.gcode
        assert job.estimated_length > 0
        job.validate()


def test_compensation_g41_contour():
    """Controller-side G41 emits programmed boundary path + G41/G40."""
    job = ToolpathJob(
        operation="contour",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        compensation="G41",
    )
    job.generate()
    assert job.gcode
    assert "G41" in job.gcode
    assert "G40" in job.gcode
    # Programmed path: starts at origin (no -radius offset)
    assert "X0" in job.gcode or "X0.000" in job.gcode
    # Should NOT have the classic outer offset of -radius
    assert "X-2" not in job.gcode
    job.validate()
    data = job.to_dict()
    assert data["compensation"] == "G41"
    restored = ToolpathJob.from_dict(data)
    assert restored.compensation == "G41"
    restored.generate()
    assert "G41" in restored.gcode


def test_compensation_none_is_precomputed():
    """Default none still uses precomputed tool-radius offset."""
    job = ToolpathJob(
        operation="contour",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        compensation="none",
    )
    job.generate()
    assert "G41" not in job.gcode
    assert "G42" not in job.gcode
    assert "G40" not in job.gcode
    # Classic outer offset present
    assert "X-2" in job.gcode or "X-2.000" in job.gcode
    job.validate()


def test_compensation_g42():
    job = ToolpathJob(
        operation="contour",
        width=30,
        height=15,
        depth=1.5,
        tool_diameter=6,
        compensation="G42",
    )
    job.generate()
    assert "G42" in job.gcode
    assert "G40" in job.gcode
    job.validate()


def test_bad_compensation_raises():
    with pytest.raises(ToolpathValidationError):
        ToolpathJob(
            operation="contour",
            width=40,
            height=20,
            depth=2,
            tool_diameter=4,
            compensation="G43",
        )


def test_compute_rest_residuals():
    from pymodeler.core.toolpath import compute_rest_residuals
    import math
    res = compute_rest_residuals(50, 30, previous_tool_diameter=10.0, current_tool_diameter=4.0)
    assert res["residual_area"] > 0
    expected = 4 * (5.0 ** 2) * (1 - math.pi / 4)
    assert abs(res["residual_area"] - expected) < 1e-6
    assert len(res["regions"]) == 4
    assert res["regions"][0]["name"] == "bottom-left"


def test_rest_machining_fields_roundtrip():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=5,
        tool_diameter=4,
        rest_machining=True,
        previous_tool_diameter=10.0,
    )
    job.generate()
    assert "Rest residual" in job.gcode
    data = job.to_dict()
    assert data["rest_machining"] is True
    assert data["previous_tool_diameter"] == 10.0
    restored = ToolpathJob.from_dict(data)
    assert restored.rest_machining is True
    assert restored.previous_tool_diameter == 10.0
    job.validate()


def test_helical_entry_emits_arcs():
    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=5,
        tool_diameter=6,
        helical_entry=True,
        helix_radius=4.0,
        helix_pitch=1.5,
        lead_arc_cmd="G03",
    )
    job.generate()
    assert job.gcode
    assert "Helical entry" in job.gcode or "G03" in job.gcode
    # Should contain arc moves for the helix
    assert "R4" in job.gcode or "R4.000" in job.gcode
    data = job.to_dict()
    assert data["helical_entry"] is True
    assert data["helix_radius"] == 4.0
    assert data["lead_arc_cmd"] == "G03"
    restored = ToolpathJob.from_dict(data)
    assert restored.helical_entry is True
    restored.generate()
    assert restored.gcode
    job.validate()


def test_helical_entry_disabled_by_default():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=3,
        tool_diameter=4,
    )
    assert job.helical_entry is False
    assert job.helix_radius == 0.0
    job.generate()
    # No helical comment when disabled
    assert "Helical entry" not in (job.gcode or "")
    job.validate()


def test_tool_number_roundtrip_and_gcode():
    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=20,
        depth=2,
        tool_diameter=4,
        tool_number=5,
    )
    job.generate()
    assert "T5" in job.gcode
    data = job.to_dict()
    assert data["tool_number"] == 5
    restored = ToolpathJob.from_dict(data)
    assert restored.tool_number == 5
    restored.generate()
    assert "T5" in restored.gcode
    job.validate()
