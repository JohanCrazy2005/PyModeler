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
    assert vals["closed"] is False
    # Switch to polyline hides spline controls
    dlg.path_type_combo.setCurrentText("polyline")
    assert not dlg.spline_segments_spin.isVisible()
    # Closed checkbox visible for polyline/spline
    assert dlg.closed_check.isVisible()
    dlg.closed_check.setChecked(True)
    vals2 = dlg.get_values()
    assert vals2["closed"] is True
    # Hidden on arc
    dlg.path_type_combo.setCurrentText("arc")
    assert not dlg.closed_check.isVisible()
    vals3 = dlg.get_values()
    assert vals3["closed"] is False


def test_sweep_dialog_point_editor(app):
    dlg = SweepDialog(["sk1"])
    # Starts empty
    assert dlg.points_list.count() == 0
    assert "0 point" in dlg.points_status.text()

    # Add via spins
    dlg.new_pt_x.setValue(1.0)
    dlg.new_pt_y.setValue(2.0)
    dlg.new_pt_z.setValue(3.0)
    dlg._add_point()
    assert dlg.points_list.count() == 1
    assert "1 point" in dlg.points_status.text()
    assert dlg.path_points_edit.text().startswith("1.0,2.0,3.0")

    # Add second
    dlg.new_pt_x.setValue(4.0)
    dlg._add_point()
    assert dlg.points_list.count() == 2
    assert "2 points" in dlg.points_status.text()

    # Remove selected
    dlg.points_list.setCurrentRow(0)
    dlg._remove_selected_point()
    assert dlg.points_list.count() == 1

    # Clear
    dlg._clear_points()
    assert dlg.points_list.count() == 0
    assert dlg.path_points_edit.text() == ""

    # Text edit still drives get_values
    dlg.path_points_edit.setText("0,0,0; 5,5,5")
    assert dlg.points_list.count() == 2
    vals = dlg.get_values()
    assert vals["path_points"] == [[0.0, 0.0, 0.0], [5.0, 5.0, 5.0]]

    # Hidden on arc
    dlg.path_type_combo.setCurrentText("arc")
    assert not dlg.points_list.isVisible()
    assert not dlg.add_point_btn.isVisible()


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
    dlg.guide_closed_cb.setChecked(True)
    dlg.ruled_cb.setChecked(True)
    dlg.resample_combo.setCurrentText("uniform")
    dlg.start_cond_combo.setCurrentText("tangent")
    dlg.end_cond_combo.setCurrentText("curvature")
    vals = dlg.get_values()
    assert vals["sections"] == 4
    assert vals["start_offset"] == 1
    assert vals["guide_rails"] == [[[0.0, 0.0, 0.0], [0.0, 20.0, 0.0]], [[5.0, 0.0, 0.0], [5.0, 20.0, 0.0]]]
    assert vals["guide_closed"] is True
    assert vals["ruled"] is True
    assert vals["resample_method"] == "uniform"
    assert vals["start_condition"] == "tangent"
    assert vals["end_condition"] == "curvature"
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
    # Smoke: window constructs and has expected menu structure
    assert win is not None
    # Additional smoke that creation methods exist
    assert hasattr(win, "_create_sweep")
    assert hasattr(win, "_create_loft")
    assert hasattr(win, "_create_pattern")
    assert hasattr(win, "_create_extrude")


def test_sweep_feature_roundtrip(app):
    part = Part(name="P")
    sid = "sk1"
    feat = SweepFeature(sketch_id=sid, distance=5.0, path_points=[[0,0,0],[10,0,0]], path_type="polyline")
    part.add_feature(feat)
    assert part.feature_history.features[0].get("path_points") == [[0, 0, 0], [10, 0, 0]]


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
