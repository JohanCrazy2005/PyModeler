"""Tests for FeatureTreeWidget + PropertyPanel wiring into MainWindow."""

import pytest

try:
    from PyQt6.QtWidgets import QApplication, QDockWidget
    from pymodeler.ui.main_window import MainWindow
    from pymodeler.core import ExtrudeFeature, create_rectangle_sketch
    HAS_QT = True
except ImportError:
    HAS_QT = False
    QApplication = MainWindow = ExtrudeFeature = create_rectangle_sketch = None

pytestmark = pytest.mark.skipif(not HAS_QT, reason="PyQt6 or system libs not available")


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_main_window_has_feature_tree_and_panel(app):
    win = MainWindow()
    assert hasattr(win, "feature_tree")
    assert hasattr(win, "property_panel")
    assert win.feature_tree is not None
    assert win.property_panel is not None

    # Docks exist
    docks = win.findChildren(QDockWidget)
    names = {d.objectName() for d in docks}
    assert "feature_tree_dock" in names
    assert "property_panel_dock" in names
    win.close()


def test_feature_tree_bound_to_current_part(app):
    win = MainWindow()
    part = win.current_part
    assert win.feature_tree.history is part.feature_history
    assert win.property_panel.history is part.feature_history
    assert win.property_panel.parameters is part.parameters
    win.close()


def test_add_feature_refreshes_tree_and_rollback(app):
    win = MainWindow()
    part = win.current_part
    sk = create_rectangle_sketch(width=4.0, height=3.0, name="Rect")
    part.add_sketch(sk)
    feat = ExtrudeFeature(sketch_id=sk.id, distance=5.0, name="Base")
    part.feature_history.add(feat.to_dict())
    win._bind_feature_ui_to_part(part)
    win._refresh_part_in_scene(part)

    assert win.feature_tree.count() >= 1
    # At least the extrude (sketch placeholder may also be present)
    texts = [win.feature_tree.item(i).text() for i in range(win.feature_tree.count())]
    assert any("Base" in t or "Extrude" in t or "extrude" in t.lower() for t in texts)

    # Rollback after first feature (index 1 means after the 0-th)
    # Find the extrude index
    extrude_idx = None
    for i in range(win.feature_tree.count()):
        if "extrude" in win.feature_tree.item(i).text().lower() or "Base" in win.feature_tree.item(i).text():
            extrude_idx = i
            break
    if extrude_idx is not None:
        win.feature_tree._set_rollback(extrude_idx)
        assert part.feature_history.rollback_marker == extrude_idx
        # After rollback the later items (if any) show suppressed
        win.feature_tree._set_rollback(None)
        assert part.feature_history.rollback_marker is None

    win.close()


def test_property_panel_receives_selection_signal(app):
    win = MainWindow()
    part = win.current_part
    sk = create_rectangle_sketch()
    part.add_sketch(sk)
    feat = ExtrudeFeature(sketch_id=sk.id, distance=2.0, name="TestEx")
    part.feature_history.add(feat.to_dict())
    win._bind_feature_ui_to_part(part)

    # Select first item if any
    if win.feature_tree.count() > 0:
        win.feature_tree.setCurrentRow(0)
        # Signal should have populated the panel
        # (exact feature type may be sketch placeholder or extrude)
        assert win.property_panel.current_feature is not None or win.feature_tree.count() == 0
    win.close()


def test_open_sketch_requested_opens_editor(app, monkeypatch):
    """Feature tree open_sketch_requested launches SketchEditorDialog without blocking."""
    win = MainWindow()
    part = win.current_part
    sk = create_rectangle_sketch(width=5.0, height=3.0, name="OpenMe")
    part.add_sketch(sk)
    win._bind_feature_ui_to_part(part)

    opened = {}

    def fake_exec(self):
        opened["dialog"] = self
        opened["sketch"] = self.editor.sketch
        return 1

    monkeypatch.setattr("pymodeler.ui.main_window.SketchEditorDialog.exec", fake_exec)

    win._on_open_sketch_requested(sk.id)
    assert "dialog" in opened
    assert opened["sketch"] is sk
    assert opened["sketch"].name == "OpenMe"

    # Missing sketch is graceful
    win._on_open_sketch_requested("missing_id")
    # no crash, status updated

    win.close()
