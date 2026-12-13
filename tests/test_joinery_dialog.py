"""Tests for JoineryRulesDialog (headless-friendly instantiation)."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QApplication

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
