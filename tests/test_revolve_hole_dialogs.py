"""Tests for RevolveDialog and HoleDialog creation dialogs."""

import pytest

try:
    from PyQt6.QtWidgets import QApplication
    from pymodeler.ui.main_window import RevolveDialog, HoleDialog, MainWindow
    HAS_QT = True
except ImportError:
    HAS_QT = False
    QApplication = RevolveDialog = HoleDialog = MainWindow = None

from pymodeler.core import Part
from pymodeler.core.features_core_b import RevolveFeature, HoleFeature


pytestmark = pytest.mark.skipif(not HAS_QT, reason="PyQt6 or system libs not available")


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_revolve_dialog_creation(app):
    dlg = RevolveDialog(["sk1", "sk2"])
    assert dlg.windowTitle() == "Revolve"
    dlg.sketch_combo.setCurrentText("sk1")
    dlg.angle_spin.setValue(180.0)
    dlg.segments_spin.setValue(24)
    dlg.symmetric_check.setChecked(True)
    dlg.operation_combo.setCurrentText("join")
    vals = dlg.get_values()
    assert vals["sketch_id"] == "sk1"
    assert vals["angle"] == 180.0
    assert vals["segments"] == 24
    assert vals["symmetric"] is True
    assert vals["operation"] == "join"


def test_hole_dialog_creation(app):
    dlg = HoleDialog()
    assert dlg.windowTitle() == "Hole"
    dlg.diameter_spin.setValue(8.0)
    dlg.depth_spin.setValue(15.0)
    dlg.extent_combo.setCurrentText("through_all")
    dlg.operation_combo.setCurrentText("cut")
    vals = dlg.get_values()
    assert vals["diameter"] == 8.0
    assert vals["depth"] == 15.0
    assert vals["extent"] == "through_all"
    assert vals["operation"] == "cut"


def test_main_window_has_revolve_hole_actions(app):
    win = MainWindow()
    assert hasattr(win, "_create_revolve")
    assert hasattr(win, "_create_hole")


def test_revolve_feature_roundtrip(app):
    part = Part(name="P")
    feat = RevolveFeature(sketch_id="sk1", angle=270.0, segments=32)
    part.add_feature(feat)
    assert part.feature_history.features[0]["type"] == "revolve"
    assert part.feature_history.features[0]["angle"] == 270.0


def test_hole_feature_roundtrip(app):
    part = Part(name="P")
    feat = HoleFeature(diameter=5.0, depth=12.0, extent="blind")
    part.add_feature(feat)
    assert part.feature_history.features[0]["type"] == "hole"
    assert part.feature_history.features[0]["diameter"] == 5.0
