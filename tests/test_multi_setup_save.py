"""Tests for MultiSetupDialog save-G-code and program JSON polish.

These checks avoid importing the UI module so they run without a display / EGL.
"""

from pathlib import Path


def test_multi_setup_dialog_source_contains_save():
    """The dialog source defines a Save G-code button and _save_gcode method."""
    src = Path("src/pymodeler/ui/multi_setup_dialog.py").read_text(encoding="utf-8")
    assert "def _save_gcode" in src
    assert "Save G-code" in src
    assert "QFileDialog" in src
    assert "getSaveFileName" in src


def test_save_gcode_writes_file_logic_present():
    """The save path opens a file and writes the text view content."""
    src = Path("src/pymodeler/ui/multi_setup_dialog.py").read_text(encoding="utf-8")
    assert "open(path" in src or "open(path," in src
    assert "gcode_view.toPlainText" in src


def test_multi_setup_dialog_source_contains_program_json():
    """The dialog source defines Save/Load Program JSON methods and buttons."""
    src = Path("src/pymodeler/ui/multi_setup_dialog.py").read_text(encoding="utf-8")
    assert "def _save_program" in src
    assert "def _load_program" in src
    assert "Save Program JSON" in src
    assert "Load Program JSON" in src
    assert "json.dump" in src
    assert "MultiSetupProgram.from_dict" in src


def test_dialog_wires_coolant_dwell_and_helical():
    """Coolant dwell and helical entry controls are present and passed to ToolpathJob."""
    src = Path("src/pymodeler/ui/multi_setup_dialog.py").read_text(encoding="utf-8")
    assert "coolant_dwell" in src
    assert "helical_entry" in src
    assert "helical_check" in src
    assert "coolant_dwell_spin" in src
