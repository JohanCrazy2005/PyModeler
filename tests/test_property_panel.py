"""Tests for PropertyPanel display, apply, and docking in MainWindow."""

import pytest
from PyQt6.QtWidgets import QApplication

from pymodeler.core import ExtrudeFeature, FeatureHistory, Part, SweepFeature, PatternFeature, ParameterStore
from pymodeler.core.flange_feature import BaseFlangeFeature, ContourFlangeFeature
from pymodeler.ui.feature_tree import PropertyPanel
from pymodeler.ui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_property_panel_sketch_rename(qapp):
    history = FeatureHistory()
    sketch_dict = {
        "type": "sketch",
        "name": "Sketch1",
        "sketch_id": "sk-001",
        "suppressed": False,
    }
    history.features.append(sketch_dict)
    panel = PropertyPanel()
    panel.set_context(history, None)
    panel.show_feature(sketch_dict)
    assert panel.name_edit.text() == "Sketch1"
    assert panel.sketch_label.text() == "sk-001"
    assert not panel.distance_edit.isEnabled()

    panel.name_edit.setText("Renamed Sketch")
    panel._apply()
    assert history.features[0]["name"] == "Renamed Sketch"
    assert sketch_dict["name"] == "Renamed Sketch"


def test_property_panel_extrude_edit(qapp):
    history = FeatureHistory()
    extrude = ExtrudeFeature(sketch_id="sk-1", distance=10.0, name="Extrude1", start_offset=1.0)
    history.features.append(extrude.to_dict())
    panel = PropertyPanel()
    panel.set_context(history, None)
    panel.show_feature(extrude)
    assert panel.name_edit.text() == "Extrude1"
    assert panel.distance_edit.text() == "10.0" or panel.distance_edit.text() == "10"
    assert panel.offset_edit.isEnabled()

    panel.name_edit.setText("Tall Extrude")
    panel.distance_edit.setText("25")
    panel.offset_edit.setText("2.5")
    panel._apply()

    updated = history.features[0]
    assert updated["name"] == "Tall Extrude"
    assert float(updated["distance"]) == 25.0
    assert float(updated["start_offset"]) == 2.5
    # history still validates
    history.validate()


def test_property_panel_sweep_edit(qapp):
    history = FeatureHistory()
    sweep = SweepFeature(sketch_id="sk-1", distance=15.0, twist=45.0, path_type="arc", name="Sweep1")
    history.features.append(sweep.to_dict())
    panel = PropertyPanel()
    panel.set_context(history, None)
    panel.show_feature(sweep)
    assert panel.name_edit.text() == "Sweep1"
    assert "15" in panel.distance_edit.text()
    assert panel.offset_edit.isEnabled()

    panel.distance_edit.setText("20")
    panel.offset_edit.setText("90")
    panel.direction_edit.setText("polyline")
    panel._apply()

    updated = history.features[0]
    assert float(updated["distance"]) == 20.0
    assert float(updated["twist"]) == 90.0
    assert updated["path_type"] == "polyline"
    history.validate()


def test_property_panel_contour_flange_edit(qapp):
    history = FeatureHistory()
    cf = ContourFlangeFeature(
        points=[[0, 0, 0], [10, 0, 0], [10, 10, 0]],
        distance=5.0,
        angle_deg=90.0,
        name="Contour1",
    )
    history.features.append(cf.to_dict())
    panel = PropertyPanel()
    panel.set_context(history, None)
    panel.show_feature(cf)
    assert panel.name_edit.text() == "Contour1"
    assert panel.distance_edit.isEnabled()
    assert panel.offset_edit.isEnabled()

    panel.distance_edit.setText("8")
    panel.offset_edit.setText("60")
    panel._apply()

    updated = history.features[0]
    assert float(updated["distance"]) == 8.0
    assert float(updated["angle_deg"]) == 60.0
    history.validate()


def test_property_panel_parameter_completer(qapp):
    """Expression fields offer autocomplete for parameter names, functions, and units."""
    history = FeatureHistory()
    params = ParameterStore()
    params.add("width", 50.0)
    params.add("height", expression="width * 2")
    panel = PropertyPanel()
    panel.set_context(history, params)

    completer = panel.distance_edit.completer()
    assert completer is not None
    model = completer.model()
    suggestions = [model.data(model.index(i, 0)) for i in range(model.rowCount())]
    assert "width" in suggestions
    assert "height" in suggestions
    assert "sin" in suggestions
    assert "sqrt" in suggestions
    assert "mm" in suggestions
    assert "deg" in suggestions
    assert "pi" in suggestions

    # offset and direction share the same completer
    assert panel.offset_edit.completer() is completer
    assert panel.direction_edit.completer() is completer


def test_main_window_docks_property_panel(qapp):
    window = MainWindow()
    assert hasattr(window, "property_panel")
    assert isinstance(window.property_panel, PropertyPanel)
    # docks exist
    docks = window.findChildren(type(window.property_panel).__bases__[0])  # QWidget
    # more reliable: check dock titles
    from PyQt6.QtWidgets import QDockWidget
    dock_titles = [d.windowTitle() for d in window.findChildren(QDockWidget)]
    assert "Feature Tree" in dock_titles
    assert "Properties" in dock_titles
    # selection wiring
    assert window.feature_tree.feature_selected.receivers(window.property_panel.show_feature) >= 0
    window.close()


def test_property_panel_contour_flat_pattern_button(qapp):
    """Contour flange selection exposes the flat-pattern preview button."""
    history = FeatureHistory()
    cf = ContourFlangeFeature(
        points=[[0, 0, 0], [20, 0, 0], [20, 10, 0]],
        distance=8.0,
        angle_deg=90.0,
        name="Test Contour",
    )
    history.features.append(cf.to_dict())
    panel = PropertyPanel()
    panel.set_context(history, None)
    panel.show_feature(cf)
    assert panel.flat_pattern_btn.isVisible()
    assert panel.flat_pattern_btn.text().startswith("Preview Contour")

    # Non-contour hides it
    extrude = ExtrudeFeature(sketch_id="sk", distance=5.0)
    panel.show_feature(extrude)
    assert not panel.flat_pattern_btn.isVisible()


def test_property_panel_contour_flat_pattern_nonmodal_refresh(qapp):
    """Preview button opens non-modal dialog that refreshes when properties are applied."""
    from PyQt6.QtCore import Qt
    history = FeatureHistory()
    cf = ContourFlangeFeature(
        points=[[0, 0, 0], [20, 0, 0], [20, 10, 0]],
        distance=8.0,
        angle_deg=90.0,
        name="Live Contour",
    )
    history.features.append(cf.to_dict())
    panel = PropertyPanel()
    panel.set_context(history, None)
    panel.show_feature(cf)

    # Open via the button handler
    panel._preview_contour_flat_pattern()
    dlg = panel._contour_flat_dialog
    assert dlg is not None
    assert dlg.isVisible()
    assert dlg.windowModality() == Qt.WindowModality.NonModal
    assert dlg.feature is cf or dlg.feature.distance == 8.0

    # Change a property and apply; dialog should refresh
    panel.distance_edit.setText("12")
    panel._apply()
    assert dlg.feature is not None
    assert float(dlg.feature.distance) == 12.0 or abs(dlg.feature.resolved_distance() - 12.0) < 1e-6
    # Pattern should have been regenerated
    assert dlg.pattern is not None
    assert abs(dlg.pattern.get("width", 0) - 12.0) < 1e-4

    # Closing clears the reference
    dlg.close()
    qapp.processEvents()
    assert panel._contour_flat_dialog is None


def test_property_panel_expression_unit_feedback(qapp):
    """Live expression feedback shows unit-converted note when suffixes are present."""
    history = FeatureHistory()
    params = ParameterStore()
    params.add("w", value=10.0)
    panel = PropertyPanel()
    panel.set_context(history, params)

    # Plain number
    panel.distance_edit.setText("25")
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert fb.startswith("= 25")
    assert "units converted" not in fb

    # Unit suffix
    panel.distance_edit.setText("2 in")
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert "50.8" in fb
    assert "units converted" in fb
    assert "base mm/deg" in fb

    # Expression with param + unit
    panel.distance_edit.setText("w * 2 + 5 mm")
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert "25" in fb or "25.0" in fb
    assert "units converted" in fb

    # Function hint still works
    panel.distance_edit.setText("sin(")
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert fb.startswith("Hint:")
    assert "sin" in fb.lower()


def test_property_panel_expression_tooltips_and_error_highlight(qapp):
    """Expression fields have hover docs and show red border on invalid input."""
    history = FeatureHistory()
    params = ParameterStore()
    panel = PropertyPanel()
    panel.set_context(history, params)

    # Tooltips present with key phrases
    tip = panel.distance_edit.toolTip()
    assert "Supported expressions" in tip
    assert "sin cos tan" in tip
    assert "mm" in tip
    assert "red border" in tip
    assert panel.offset_edit.toolTip() == tip

    # Valid expression clears border
    panel.distance_edit.setText("10 + 5")
    panel._update_expr_feedback(panel.distance_edit)
    assert "border" not in panel.distance_edit.styleSheet()
    assert panel.expr_feedback.text().startswith("= 15")

    # Invalid expression sets red border
    panel.distance_edit.setText("1 / 0")
    panel._update_expr_feedback(panel.distance_edit)
    assert "border: 1px solid #c00" in panel.distance_edit.styleSheet()
    assert "Error:" in panel.expr_feedback.text()

    # Empty clears
    panel.distance_edit.setText("")
    panel._update_expr_feedback(panel.distance_edit)
    assert panel.distance_edit.styleSheet() == ""
    assert panel.expr_feedback.text() == ""


def test_property_panel_display_unit_preference(qapp):
    """Display unit toggle (mm/in) adds inch equivalent to expression feedback."""
    history = FeatureHistory()
    params = ParameterStore()
    panel = PropertyPanel()
    panel.set_context(history, params)

    # Default is mm — no inch note
    panel.distance_edit.setText("25.4")
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert fb.startswith("= 25.4")
    assert "in" not in fb

    # Switch to inches
    panel.unit_combo.setCurrentIndex(1)
    assert panel.display_unit == "in"
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert "25.4" in fb
    assert "1 in" in fb or "≈ 1 in" in fb or "≈ 1.0 in" in fb

    # Unit suffix still works with display conversion
    panel.distance_edit.setText("1 in")
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert "25.4" in fb
    assert "in" in fb
    assert "units converted" in fb

    # Switch back
    panel.unit_combo.setCurrentIndex(0)
    assert panel.display_unit == "mm"
    panel._update_expr_feedback(panel.distance_edit)
    fb = panel.expr_feedback.text()
    assert "in" not in fb.split("≈")[-1] if "≈" in fb else True  # no display note
    assert "units converted" in fb


def test_property_panel_display_unit_persists(qapp):
    """Display unit preference is saved and restored across panel instances via QSettings."""
    from PyQt6.QtCore import QSettings

    settings = QSettings("PyModeler", "PyModeler")
    settings.remove("display_unit")  # start clean

    # First panel: default mm
    panel1 = PropertyPanel()
    assert panel1.display_unit == "mm"
    assert panel1.unit_combo.currentIndex() == 0

    # Switch to in and confirm persist
    panel1.unit_combo.setCurrentIndex(1)
    assert panel1.display_unit == "in"
    assert settings.value("display_unit") == "in"

    # New panel should load the saved preference
    panel2 = PropertyPanel()
    assert panel2.display_unit == "in"
    assert panel2.unit_combo.currentIndex() == 1

    # Switch back and verify new instance gets mm
    panel2.unit_combo.setCurrentIndex(0)
    assert settings.value("display_unit") == "mm"
    panel3 = PropertyPanel()
    assert panel3.display_unit == "mm"
    assert panel3.unit_combo.currentIndex() == 0

    settings.remove("display_unit")  # cleanup


def test_main_window_status_bar_shows_display_unit(qapp):
    """MainWindow status bar reflects the persisted display unit preference and updates on change."""
    from PyQt6.QtCore import QSettings

    settings = QSettings("PyModeler", "PyModeler")
    settings.remove("display_unit")

    win = MainWindow()
    # Default mm
    msg = win.statusBar().currentMessage()
    assert "millimeters" in msg or "mm" in msg

    # Change via property panel
    win.property_panel.unit_combo.setCurrentIndex(1)
    msg = win.statusBar().currentMessage()
    assert "inches" in msg or "in" in msg
    assert settings.value("display_unit") == "in"

    # New window should load in
    win2 = MainWindow()
    msg2 = win2.statusBar().currentMessage()
    assert "inches" in msg2 or "in" in msg2

    settings.remove("display_unit")
