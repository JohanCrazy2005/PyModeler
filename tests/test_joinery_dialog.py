"""Tests for JoineryRulesDialog (headless-friendly instantiation)."""

from __future__ import annotations

import pytest

try:
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from pymodeler.ui.joinery_dialog import JoineryRulesDialog
    from pymodeler.core.joinery import create_default_joinery_rules
    HAS_QT = True
except ImportError:
    HAS_QT = False
    QApplication = QMessageBox = JoineryRulesDialog = create_default_joinery_rules = None

pytestmark = pytest.mark.skipif(not HAS_QT, reason="PyQt6 or system libs (EGL) not available")


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_joinery_dialog_creates(qapp):
    dlg = JoineryRulesDialog()
    assert dlg.windowTitle() == "Joinery Rules"
    assert dlg.rules is not None
    assert len(dlg.rules.rules) >= 6
    # Table should have been populated with suggestions
    assert dlg.table.rowCount() > 0
    # Persistence actions exist
    assert hasattr(dlg, "_save")
    assert hasattr(dlg, "_load")
    assert hasattr(dlg, "_import_rules")
    assert hasattr(dlg, "_paste_import")
    assert hasattr(dlg, "_do_bulk_import")
    assert hasattr(dlg, "_export_rules")
    assert hasattr(dlg, "_add_rule")
    assert hasattr(dlg, "_edit_rule")
    assert hasattr(dlg, "_remove_rule")
    assert hasattr(dlg, "_duplicate_rule")
    assert hasattr(dlg, "_selected_rule")
    dlg.close()


def test_joinery_dialog_filter(qapp):
    dlg = JoineryRulesDialog()
    # Force a specific filter
    dlg.material_combo.setCurrentText("wood")
    dlg.thickness_spin.setValue(18.0)
    dlg.joint_combo.setCurrentText("dowel")
    dlg._refresh_suggestions()
    # Should still have rows (defaults contain matching dowels)
    assert dlg.table.rowCount() >= 1
    # Column count includes the fastener-fit and score columns
    assert dlg.table.columnCount() == 8
    dlg.close()


def test_joinery_dialog_fastener_fit_column(qapp):
    """When an edge length is known, the # Fit column shows fastener counts."""
    dlg = JoineryRulesDialog()
    # Simulate an Auto-from-selection edge length
    dlg._last_edge_length = 400.0
    dlg.thickness_spin.setValue(18.0)
    dlg._refresh_suggestions()
    assert dlg.table.rowCount() >= 1
    # At least one row should have a numeric fastener count > 0
    found_numeric = False
    for row in range(dlg.table.rowCount()):
        item = dlg.table.item(row, 6)
        assert item is not None
        text = item.text()
        if text.isdigit() and int(text) >= 1:
            found_numeric = True
            break
    assert found_numeric, "Expected at least one rule to show a positive fastener count for 400 mm edge"
    dlg.close()


def test_joinery_dialog_score_column(qapp):
    """Score column reflects n*100 + strength when edge length is known."""
    dlg = JoineryRulesDialog()
    dlg._last_edge_length = 400.0
    dlg._refresh_suggestions()
    assert dlg.table.rowCount() >= 1
    scores = []
    for row in range(dlg.table.rowCount()):
        item = dlg.table.item(row, 7)
        assert item is not None
        text = item.text()
        assert text.isdigit() or (text.startswith("-") and text[1:].isdigit())
        scores.append(float(text))
        # Tooltip should explain the score formula
        tip = item.toolTip()
        assert "Score =" in tip or "strength" in tip.lower() or "Cannot place" in tip
    # At least one score should be > strength-only (i.e. incorporate n*100)
    assert any(s >= 100 for s in scores), "Expected at least one rule with n*100 scoring for 400 mm edge"
    dlg.close()


def test_joinery_dialog_ranking_tooltips(qapp):
    """Header and cell tooltips explain # Fit and Score ranking."""
    dlg = JoineryRulesDialog()
    # Header tooltips
    fit_header = dlg.table.horizontalHeaderItem(6)
    score_header = dlg.table.horizontalHeaderItem(7)
    assert fit_header is not None and fit_header.toolTip()
    assert "fastener" in fit_header.toolTip().lower()
    assert score_header is not None and score_header.toolTip()
    assert "score" in score_header.toolTip().lower() or "strength" in score_header.toolTip().lower()

    # With edge length, cells get detailed tooltips
    dlg._last_edge_length = 300.0
    dlg._refresh_suggestions()
    assert dlg.table.rowCount() >= 1
    fit_item = dlg.table.item(0, 6)
    score_item = dlg.table.item(0, 7)
    assert fit_item is not None and fit_item.toolTip()
    assert "fastener" in fit_item.toolTip().lower()
    assert score_item is not None and score_item.toolTip()
    assert "Score" in score_item.toolTip() or "strength" in score_item.toolTip().lower()
    dlg.close()


def test_bulk_import_via_dialog_helper(qapp):
    """Directly exercise the bulk-import helper used by the dialog."""
    dlg = JoineryRulesDialog()
    initial = len(dlg.rules.rules)
    new_rules = [
        {"name": "Test Import Rule", "joint_type": "screw", "strength_rating": 2},
        {"name": "18mm Dowel Joint", "joint_type": "dowel"},  # duplicate name
    ]
    # Mock the question dialog to choose "No" (skip)
    from unittest.mock import patch
    with patch("pymodeler.ui.joinery_dialog.QMessageBox.question", return_value=QMessageBox.StandardButton.No):
        with patch("pymodeler.ui.joinery_dialog.QMessageBox.information"):
            dlg._do_bulk_import(new_rules)
    # One added, one skipped
    assert len(dlg.rules.rules) == initial + 1
    assert dlg.rules.get_rule_by_name("Test Import Rule") is not None
    dlg.close()


def test_duplicate_rule(qapp):
    """Duplicate creates a new rule with a unique name and increments the store."""
    dlg = JoineryRulesDialog()
    initial = len(dlg.rules.rules)
    # Select the first row
    dlg.table.selectRow(0)
    from unittest.mock import patch
    with patch("pymodeler.ui.joinery_dialog.QMessageBox.information"):
        dlg._duplicate_rule()
    assert len(dlg.rules.rules) == initial + 1
    # The new rule should have a name containing "(copy)"
    names = [r.get("name", "") for r in dlg.rules.rules]
    assert any("(copy)" in n for n in names)
    dlg.close()
