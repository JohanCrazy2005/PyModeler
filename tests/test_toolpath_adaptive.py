"""Tests for adaptive stepover on pocket toolpaths."""

import pytest

from pymodeler.core.toolpath import ToolpathJob, ToolpathValidationError


def test_adaptive_stepover_concentric_more_passes():
    base = ToolpathJob(
        operation="pocket",
        width=60,
        height=40,
        depth=2,
        tool_diameter=6,
        strategy="concentric",
        stepover_fraction=0.6,
        adaptive_stepover=False,
    )
    adaptive = ToolpathJob(
        operation="pocket",
        width=60,
        height=40,
        depth=2,
        tool_diameter=6,
        strategy="concentric",
        stepover_fraction=0.6,
        adaptive_stepover=True,
        adaptive_outer_factor=0.35,
    )
    base.generate()
    adaptive.generate()
    assert adaptive.gcode
    assert adaptive.estimated_length > base.estimated_length  # denser outer passes
    # Adaptive should still validate
    adaptive.validate()
    data = adaptive.to_dict()
    assert data["adaptive_stepover"] is True
    assert data["adaptive_outer_factor"] == 0.35
    restored = ToolpathJob.from_dict(data)
    assert restored.adaptive_stepover is True
    restored.generate()
    assert restored.gcode


def test_adaptive_factor_bounds():
    with pytest.raises(ToolpathValidationError):
        ToolpathJob(
            operation="pocket",
            width=50,
            height=30,
            depth=2,
            tool_diameter=6,
            adaptive_outer_factor=0.1,
        )
    with pytest.raises(ToolpathValidationError):
        ToolpathJob(
            operation="pocket",
            width=50,
            height=30,
            depth=2,
            tool_diameter=6,
            adaptive_outer_factor=1.5,
        )


def test_adaptive_facing_more_passes():
    """Adaptive stepover on facing produces denser coverage near stock edges."""
    base = ToolpathJob(
        operation="pocket",
        width=80,
        height=50,
        depth=2,
        tool_diameter=8,
        strategy="facing",
        stepover_fraction=0.55,
        adaptive_stepover=False,
    )
    adaptive = ToolpathJob(
        operation="pocket",
        width=80,
        height=50,
        depth=2,
        tool_diameter=8,
        strategy="facing",
        stepover_fraction=0.55,
        adaptive_stepover=True,
        adaptive_outer_factor=0.35,
    )
    base.generate()
    adaptive.generate()
    assert adaptive.gcode
    assert adaptive.estimated_length > base.estimated_length
    adaptive.validate()
    data = adaptive.to_dict()
    assert data["strategy"] == "facing"
    assert data["adaptive_stepover"] is True
    restored = ToolpathJob.from_dict(data)
    restored.generate()
    assert restored.gcode
    assert restored.estimated_length > base.estimated_length


def test_adaptive_spiral_and_zigzag():
    for strat in ("spiral", "zigzag"):
        job = ToolpathJob(
            operation="pocket",
            width=50,
            height=30,
            depth=3,
            tool_diameter=5,
            strategy=strat,
            adaptive_stepover=True,
            adaptive_outer_factor=0.4,
        )
        job.generate()
        assert job.gcode
        assert job.estimated_length > 0
        job.validate()


def test_adaptive_spiral_morph_archimedean_denser():
    """Adaptive radial pitch should produce more path segments for spiral-family strategies."""
    for strat in ("spiral", "morph", "archimedean"):
        base = ToolpathJob(
            operation="pocket",
            width=60,
            height=40,
            depth=2,
            tool_diameter=6,
            strategy=strat,
            stepover_fraction=0.5,
            adaptive_stepover=False,
        )
        adaptive = ToolpathJob(
            operation="pocket",
            width=60,
            height=40,
            depth=2,
            tool_diameter=6,
            strategy=strat,
            stepover_fraction=0.5,
            adaptive_stepover=True,
            adaptive_outer_factor=0.35,
        )
        base.generate()
        adaptive.generate()
        base_g01 = sum(1 for line in base.gcode.splitlines() if line.startswith("G01"))
        ad_g01 = sum(1 for line in adaptive.gcode.splitlines() if line.startswith("G01"))
        assert ad_g01 >= base_g01, f"{strat}: expected denser or equal path, got {ad_g01} vs {base_g01}"
        assert "adaptive=True" in adaptive.gcode
        adaptive.validate()


def test_adaptive_zigzag_emits_denser_outer_passes():
    """Adaptive zigzag should produce more Y-steps near edges (more G01 lines)."""
    base = ToolpathJob(
        operation="pocket",
        width=60,
        height=40,
        depth=2,
        tool_diameter=6,
        strategy="zigzag",
        stepover_fraction=0.5,
        adaptive_stepover=False,
    )
    adaptive = ToolpathJob(
        operation="pocket",
        width=60,
        height=40,
        depth=2,
        tool_diameter=6,
        strategy="zigzag",
        stepover_fraction=0.5,
        adaptive_stepover=True,
        adaptive_outer_factor=0.35,
    )
    base.generate()
    adaptive.generate()
    base_g01 = sum(1 for line in base.gcode.splitlines() if line.startswith("G01"))
    ad_g01 = sum(1 for line in adaptive.gcode.splitlines() if line.startswith("G01"))
    assert ad_g01 > base_g01, f"expected denser path, got {ad_g01} vs {base_g01}"
    assert "adaptive=True" in adaptive.gcode
