"""Tests for interactive creation dialogs of Sweep / Loft / Pattern / Extrude."""

import pytest

try:
    from PyQt6.QtWidgets import QApplication
    from pymodeler.ui.main_window import SweepDialog, LoftDialog, PatternDialog, ExtrudeDialog, MainWindow
    HAS_QT = True
except ImportError:
    HAS_QT = False
    QApplication = SweepDialog = LoftDialog = PatternDialog = ExtrudeDialog = MainWindow = None

from pymodeler.core import Part
from pymodeler.core.features_more import SweepFeature


pytestmark = pytest.mark.skipif(not HAS_QT, reason="PyQt6 or system libs not available")


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_sweep_dialog_creation(app):
    dlg = SweepDialog(["sk1", "sk2"])
    assert dlg.windowTitle() == "Sweep"
    dlg.sketch_combo.setCurrentText("sk1")
    dlg.distance_spin.setValue(15.0)
    dlg.twist_spin.setValue(45.0)
    dlg.path_type_combo.setCurrentText("spline")
    assert dlg.spline_segments_spin.isVisible()
    assert not dlg.arc_radius_spin.isVisible()
    dlg.spline_segments_spin.setValue(48)
    dlg.path_points_edit.setText("0,0,0; 10,0,0; 10,10,5")
    dlg.operation_combo.setCurrentText("join")
    vals = dlg.get_values()
    assert vals["sketch_id"] == "sk1"
    assert vals["distance"] == 15.0
    assert vals["path_type"] == "spline"
    assert vals["path_points"] == [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [10.0, 10.0, 5.0]]
    assert vals["twist"] == 45.0
    assert vals["operation"] == "join"
    assert vals["spline_segments"] == 48
    assert "arc_radius" not in vals
    # Switch to polyline hides spline controls
    dlg.path_type_combo.setCurrentText("polyline")
    assert not dlg.spline_segments_spin.isVisible()


def test_sweep_dialog_arc_controls(app):
    dlg = SweepDialog(["sk1"])
    dlg.path_type_combo.setCurrentText("arc")
    assert dlg.arc_radius_spin.isVisible()
    assert not dlg.path_points_edit.isVisible()
    dlg.arc_center_x.setValue(5.0)
    dlg.arc_center_y.setValue(0.0)
    dlg.arc_center_z.setValue(2.0)
    dlg.arc_radius_spin.setValue(20.0)
    dlg.arc_start_spin.setValue(10.0)
    dlg.arc_sweep_spin.setValue(180.0)
    dlg.arc_axis_z.setValue(1.0)
    dlg.arc_segments_spin.setValue(32)
    vals = dlg.get_values()
    assert vals["path_type"] == "arc"
    assert vals["path_points"] is None
    assert vals["arc_center"] == [5.0, 0.0, 2.0]
    assert vals["arc_radius"] == 20.0
    assert vals["arc_start_angle"] == 10.0
    assert vals["arc_sweep_angle"] == 180.0
    assert abs(vals["arc_axis"][2] - 1.0) < 1e-6
    assert vals["arc_segments"] == 32
    # Switch back
    dlg.path_type_combo.setCurrentText("polyline")
    assert not dlg.arc_radius_spin.isVisible()
    assert dlg.path_points_edit.isVisible()


def test_loft_dialog_creation(app):
    dlg = LoftDialog(["a", "b"])
    dlg.sections_spin.setValue(4)
    dlg.offset_spin.setValue(1)
    dlg.guide_rails_edit.setText("0,0,0; 0,20,0 | 5,0,0; 5,20,0")
    vals = dlg.get_values()
    assert "sketch1" in vals
    assert vals["sections"] == 4
    assert vals["start_offset"] == 1
    assert vals["guide_rails"] == [[[0.0, 0.0, 0.0], [0.0, 20.0, 0.0]], [[5.0, 0.0, 0.0], [5.0, 20.0, 0.0]]]
    assert "operation" in vals


def test_pattern_dialog_creation(app):
    dlg = PatternDialog(["feat1"])
    dlg.type_combo.setCurrentText("circular")
    dlg.angle_spin.setValue(180.0)
    vals = dlg.get_values()
    assert vals["source_feature_id"] == "feat1"
    assert vals["count"] >= 2
    assert vals["pattern_type"] == "circular"
    assert vals["angle"] == 180.0


def test_main_window_has_create_actions(app):
    win = MainWindow()
    menubar = win.menuBar()
    create_menu = None
    for action in menubar.actions():
        if action.text().replace("&", "") == "Create":
            create_menu = action.menu()
            break
    assert create_menu is not None
    texts = [a.text().replace("&", "").replace("…", "") for a in create_menu.actions() if a.text()]
    assert "Extrude" in texts
    assert "Sweep" in texts
    assert "Loft" in texts
    assert "Pattern" in texts
    win.close()


def test_ensure_default_sketch_and_feature_add(app):
    part = Part(name="Test")
    win = MainWindow()
    win.current_part = part
    sid = win._ensure_default_sketch(part)
    assert sid in part.sketches
    # Simulate adding a sweep with path points
    feat = SweepFeature(sketch_id=sid, distance=5.0, path_points=[[0,0,0],[10,0,0]], path_type="polyline")
    part.feature_history.add(feat.to_dict())
    assert len(part.feature_history.features) == 1
    assert part.feature_history.features[0]["type"] == "sweep"
    assert part.feature_history.features[0].get("path_points") == [[0, 0, 0], [10, 0, 0]]
    win.close()


def test_extrude_dialog_creation(app):
    dlg = ExtrudeDialog(["sk1", "sk2"])
    assert dlg.windowTitle() == "Extrude"
    dlg.sketch_combo.setCurrentText("sk1")
    dlg.distance_spin.setValue(20.0)
    dlg.offset_spin.setValue(2.5)
    dlg.symmetric_check.setChecked(True)
    dlg.operation_combo.setCurrentText("cut")
    vals = dlg.get_values()
    assert vals["sketch_id"] == "sk1"
    assert vals["distance"] == 20.0
    assert vals["start_offset"] == 2.5
    assert vals["symmetric"] is True
    assert vals["operation"] == "cut"
    assert len(vals["direction"]) == 3
    assert abs(vals["direction"][2] - 1.0) < 1e-6
