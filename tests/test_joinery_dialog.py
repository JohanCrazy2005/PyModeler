"""Tests for JoineryRulesDialog (headless-friendly instantiation)."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QApplication, QMessageBox

from pymodeler.ui.joinery_dialog import JoineryRulesDialog
from pymodeler.core.joinery import create_default_joinery_rules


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
