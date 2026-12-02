"""Tests for interactive creation dialogs of Sweep / Loft / Pattern."""

import pytest

try:
    from PyQt6.QtWidgets import QApplication
    from pymodeler.ui.main_window import SweepDialog, LoftDialog, PatternDialog, MainWindow
    HAS_QT = True
except ImportError:
    HAS_QT = False
    QApplication = SweepDialog = LoftDialog = PatternDialog = MainWindow = None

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
    vals = dlg.get_values()
    assert vals["sketch_id"] == "sk1"
    assert vals["distance"] == 15.0
    assert vals["path_type"] == "polyline"


def test_loft_dialog_creation(app):
    dlg = LoftDialog(["a", "b"])
    vals = dlg.get_values()
    assert "sketch1" in vals
    assert vals["sections"] >= 1


def test_pattern_dialog_creation(app):
    dlg = PatternDialog(["feat1"])
    vals = dlg.get_values()
    assert vals["source_feature_id"] == "feat1"
    assert vals["count"] >= 2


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
    # Simulate adding a sweep
    feat = SweepFeature(sketch_id=sid, distance=5.0)
    part.feature_history.add(feat.to_dict())
    assert len(part.feature_history.features) == 1
    assert part.feature_history.features[0]["type"] == "sweep"
    win.close()
