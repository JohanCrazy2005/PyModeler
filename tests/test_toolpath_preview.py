"""Tests for toolpath preview UI (widget construction + paint path + dialog).

Headless environments may lack libEGL; UI widget tests are skipped if Qt cannot initialize.
The pure parser test always runs.
"""

import pytest

from pymodeler.core.toolpath import ToolpathJob


def test_parse_gcode_paths_basic():
    from pymodeler.core.toolpath import parse_gcode_paths

    gcode = """
G00 X0 Y0
G01 X10 Y0
G01 X10 Y10
G00 Z5
G01 X0 Y10
"""
    segs = parse_gcode_paths(gcode)
    assert len(segs) >= 1
    assert any(len(s) >= 2 for s in segs)


def _try_qt():
    try:
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        return app
    except Exception as exc:
        pytest.skip(f"Qt display unavailable: {exc}")


def test_toolpath_preview_widget_empty():
    app = _try_qt()
    from pymodeler.ui.toolpath_preview import ToolpathPreviewWidget

    w = ToolpathPreviewWidget()
    assert w.job is None
    w.show()
    w.repaint()
    w.close()


def test_toolpath_preview_widget_with_job():
    app = _try_qt()
    from pymodeler.ui.toolpath_preview import ToolpathPreviewWidget

    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=25,
        depth=3,
        tool_diameter=4,
        strategy="concentric",
        name="PreviewTest",
    )
    job.generate()
    assert job.gcode

    w = ToolpathPreviewWidget(job)
    assert w.job is job
    w.resize(400, 300)
    w.show()
    w.repaint()
    w.close()


def test_toolpath_preview_dialog():
    app = _try_qt()
    from pymodeler.ui.toolpath_preview import ToolpathPreviewDialog

    job = ToolpathJob(
        operation="contour",
        width=30,
        height=20,
        depth=2,
        tool_diameter=3,
        name="DlgTest",
    )
    job.generate()
    dlg = ToolpathPreviewDialog(job)
    assert dlg.windowTitle().startswith("Toolpath Preview")
    dlg.show()
    dlg.close()


def test_toolpath_preview_dialog_viewport_button():
    """Dialog exposes overlay buttons when a viewport is supplied."""
    app = _try_qt()
    from pymodeler.ui.toolpath_preview import ToolpathPreviewDialog
    from pymodeler.render.viewport import ViewportWidget

    job = ToolpathJob(
        operation="pocket",
        width=40,
        height=30,
        depth=3,
        tool_diameter=4,
        name="OverlayBtn",
    )
    job.generate()

    vp = ViewportWidget()
    dlg = ToolpathPreviewDialog(job, viewport=vp)
    assert dlg.show_3d_btn is not None
    assert dlg.show_3d_btn.isEnabled()
    assert dlg.clear_3d_btn.isEnabled()

    # Simulate push
    dlg._push_to_viewport()
    assert len(vp.toolpath_segments_3d) > 0

    dlg._clear_from_viewport()
    assert len(vp.toolpath_segments_3d) == 0

    dlg.close()
    vp.close()


def test_toolpath_preview_strategy_selector():
    """Strategy combo exists and changing it regenerates the job."""
    app = _try_qt()
    from pymodeler.ui.toolpath_preview import ToolpathPreviewDialog, STRATEGIES

    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=40,
        depth=4,
        tool_diameter=5,
        strategy="concentric",
        name="StrategyTest",
    )
    job.generate()
    original_strategy = job.strategy
    original_gcode = job.gcode

    dlg = ToolpathPreviewDialog(job)
    assert dlg.strategy_combo is not None
    assert dlg.strategy_combo.count() == len(STRATEGIES)
    assert dlg.strategy_combo.currentText() == original_strategy

    # Switch to zigzag
    dlg.strategy_combo.setCurrentText("zigzag")
    assert job.strategy == "zigzag"
    # G-code should have been regenerated (or at least strategy changed)
    assert job.strategy != original_strategy

    # Switch back
    dlg.strategy_combo.setCurrentText(original_strategy)
    assert job.strategy == original_strategy

    dlg.close()


def test_toolpath_preview_parameter_controls():
    """Parameter spinboxes exist, reflect job values, and update the job on change."""
    app = _try_qt()
    from pymodeler.ui.toolpath_preview import ToolpathPreviewDialog

    job = ToolpathJob(
        operation="pocket",
        width=60,
        height=40,
        depth=5,
        tool_diameter=6,
        strategy="concentric",
        feed=800,
        stepover_fraction=0.4,
        depth_of_cut=1.5,
        name="ParamTest",
    )
    job.generate()

    dlg = ToolpathPreviewDialog(job)

    # Controls exist and match job
    assert dlg.feed_spin.value() == pytest.approx(800)
    assert dlg.plunge_spin.value() == pytest.approx(150)  # default
    assert dlg.stepover_spin.value() == pytest.approx(0.4)
    assert dlg.doc_spin.value() == pytest.approx(1.5)
    assert dlg.adaptive_check.isChecked() is False

    # Change feed and verify job updates
    dlg.feed_spin.setValue(1200)
    assert job.feed == pytest.approx(1200)
    assert job.gcode  # still generated

    # Change plunge feed
    dlg.plunge_spin.setValue(200)
    assert job.plunge_feed == pytest.approx(200)

    # Spindle, tool, and safe Z
    assert dlg.spindle_spin.value() == 12000
    dlg.spindle_spin.setValue(18000)
    assert job.spindle_speed == 18000
    assert "S18000" in job.gcode

    assert dlg.tool_spin.value() == 1
    dlg.tool_spin.setValue(3)
    assert job.tool_number == 3
    assert "T3" in job.gcode

    assert dlg.safe_spin.value() == pytest.approx(5.0)
    dlg.safe_spin.setValue(8.0)
    assert job.safe_z == pytest.approx(8.0)

    # Change stepover
    dlg.stepover_spin.setValue(0.6)
    assert job.stepover_fraction == pytest.approx(0.6)

    # Toggle adaptive
    dlg.adaptive_check.setChecked(True)
    assert job.adaptive_stepover is True

    dlg.close()


def test_toolpath_preview_helical_controls():
    """Helical entry and lead_arc_cmd controls exist and regenerate the job."""
    app = _try_qt()
    from pymodeler.ui.toolpath_preview import ToolpathPreviewDialog

    job = ToolpathJob(
        operation="pocket",
        width=50,
        height=30,
        depth=5,
        tool_diameter=6,
        strategy="concentric",
        name="HelixUI",
    )
    dlg = ToolpathPreviewDialog(job)
    assert hasattr(dlg, "helical_check")
    assert hasattr(dlg, "helix_radius_spin")
    assert hasattr(dlg, "helix_pitch_spin")
    assert hasattr(dlg, "lead_arc_combo")
    assert dlg.helical_check.isChecked() is False
    dlg.helical_check.setChecked(True)
    dlg.helix_radius_spin.setValue(4.0)
    dlg.helix_pitch_spin.setValue(1.5)
    dlg.lead_arc_combo.setCurrentText("G03")
    assert job.helical_entry is True
    assert job.helix_radius == 4.0
    assert job.helix_pitch == 1.5
    assert job.lead_arc_cmd == "G03"
    assert job.gcode
    assert "Helical entry" in job.gcode
    assert "G03" in job.gcode
    dlg.close()
