"""Dialog for creating and previewing MultiSetupProgram G-code.

Supports sample jobs with operation type, tool number, coolant, rest-machining flag,
strategy, compensation (G41/G42), adaptive stepover, helical entry, coolant dwell,
and direct save of the generated G-code or the full program JSON.
"""

from __future__ import annotations

import json
from typing import List, Optional, Tuple

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from pymodeler.core.toolpath import MultiSetupProgram, ToolpathJob


class MultiSetupDialog(QDialog):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Multi-Setup Program")
        self.resize(760, 700)
        self.jobs: List[Tuple[ToolpathJob, int]] = []

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.name_edit = QLineEdit("Multi-Setup Program")
        form.addRow("Program name:", self.name_edit)

        self.offset_spin = QSpinBox()
        self.offset_spin.setRange(1, 9)
        self.offset_spin.setValue(1)
        form.addRow("Next work offset (1=G54):", self.offset_spin)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["pocket", "contour"])
        form.addRow("Operation for next job:", self.operation_combo)

        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(
            ["concentric", "zigzag", "spiral", "archimedean", "morph", "facing"]
        )
        self.strategy_combo.setToolTip(
            "Pocket fill strategy (concentric loop, zigzag raster, spiral, etc.)"
        )
        form.addRow("Strategy for next job:", self.strategy_combo)

        self.compensation_combo = QComboBox()
        self.compensation_combo.addItems(["none", "G41", "G42"])
        self.compensation_combo.setToolTip(
            "Controller radius compensation: G41 (left / climb for conventional CCW), "
            "G42 (right). Wear modes use the same codes with tool-table radius."
        )
        form.addRow("Compensation (G41/G42):", self.compensation_combo)

        self.tool_spin = QSpinBox()
        self.tool_spin.setRange(1, 99)
        self.tool_spin.setValue(1)
        form.addRow("Tool number for next job:", self.tool_spin)

        self.coolant_combo = QComboBox()
        self.coolant_combo.addItems(["none", "flood", "mist"])
        self.coolant_combo.setToolTip("Coolant mode for the next sample job (none / flood=M08 / mist=M07)")
        form.addRow("Coolant for next job:", self.coolant_combo)

        self.coolant_dwell_spin = QDoubleSpinBox()
        self.coolant_dwell_spin.setRange(0.0, 60.0)
        self.coolant_dwell_spin.setSingleStep(0.1)
        self.coolant_dwell_spin.setValue(0.0)
        self.coolant_dwell_spin.setDecimals(2)
        self.coolant_dwell_spin.setToolTip("Optional coolant dwell in seconds (G4 P...) after M07/M08")
        form.addRow("Coolant dwell (s):", self.coolant_dwell_spin)

        self.adaptive_check = QCheckBox("Adaptive stepover (denser near outer boundary)")
        self.adaptive_check.setToolTip(
            "When enabled, outer passes use a smaller stepover / radial pitch for better finish."
        )
        form.addRow(self.adaptive_check)

        self.outer_factor_spin = QDoubleSpinBox()
        self.outer_factor_spin.setRange(0.2, 1.0)
        self.outer_factor_spin.setSingleStep(0.05)
        self.outer_factor_spin.setValue(0.45)
        self.outer_factor_spin.setDecimals(2)
        self.outer_factor_spin.setToolTip(
            "Outer stepover factor (0.2–1.0). Smaller = denser outer passes when adaptive is on."
        )
        form.addRow("Adaptive outer factor:", self.outer_factor_spin)

        self.rest_check = QCheckBox("Rest machining (uses previous tool Ø if set)")
        form.addRow(self.rest_check)

        self.helical_check = QCheckBox("Helical entry")
        self.helical_check.setToolTip("Use a helical entry ramp instead of a straight plunge")
        form.addRow(self.helical_check)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("Add sample job")
        add_btn.clicked.connect(self._add_sample)
        clear_btn = QPushButton("Clear jobs")
        clear_btn.clicked.connect(self._clear_jobs)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(clear_btn)
        form.addRow(btn_row)
        layout.addLayout(form)

        self.list_label = QLabel("Jobs: (none)")
        layout.addWidget(self.list_label)

        self.gcode_view = QTextEdit()
        self.gcode_view.setReadOnly(True)
        self.gcode_view.setPlaceholderText("Generated G-code will appear here")
        layout.addWidget(self.gcode_view)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        gen_btn = QPushButton("Generate")
        gen_btn.clicked.connect(self._generate)
        buttons.addButton(gen_btn, QDialogButtonBox.ButtonRole.ActionRole)
        save_btn = QPushButton("Save G-code…")
        save_btn.clicked.connect(self._save_gcode)
        buttons.addButton(save_btn, QDialogButtonBox.ButtonRole.ActionRole)
        save_prog_btn = QPushButton("Save Program JSON…")
        save_prog_btn.clicked.connect(self._save_program)
        buttons.addButton(save_prog_btn, QDialogButtonBox.ButtonRole.ActionRole)
        load_prog_btn = QPushButton("Load Program JSON…")
        load_prog_btn.clicked.connect(self._load_program)
        buttons.addButton(load_prog_btn, QDialogButtonBox.ButtonRole.ActionRole)
        layout.addWidget(buttons)

    def _add_sample(self) -> None:
        coolant = self.coolant_combo.currentText()
        operation = self.operation_combo.currentText()
        strategy = self.strategy_combo.currentText()
        compensation = self.compensation_combo.currentText()
        tool_number = self.tool_spin.value()
        rest = self.rest_check.isChecked()
        adaptive = self.adaptive_check.isChecked()
        outer_factor = self.outer_factor_spin.value()
        coolant_dwell = self.coolant_dwell_spin.value()
        helical = self.helical_check.isChecked()
        # For rest machining sample, assume a larger previous tool if rest is on
        prev_diam = 12.0 if rest else 0.0
        job = ToolpathJob(
            operation=operation,
            width=40,
            height=30,
            depth=2,
            tool_diameter=6 if tool_number > 1 else 10,
            name=f"Setup{len(self.jobs)+1}",
            coolant=coolant,
            coolant_dwell=coolant_dwell,
            tool_number=tool_number,
            rest_machining=rest,
            previous_tool_diameter=prev_diam,
            strategy=strategy,
            compensation=compensation,
            adaptive_stepover=adaptive,
            adaptive_outer_factor=outer_factor,
            helical_entry=helical,
            helix_radius=3.0 if helical else 0.0,
            helix_pitch=1.0 if helical else 0.0,
        )
        offset = self.offset_spin.value()
        self.jobs.append((job, offset))
        self.offset_spin.setValue(min(9, offset + 1))
        # Auto-increment tool number for convenience
        self.tool_spin.setValue(min(99, tool_number + 1))
        self._refresh_list()

    def _clear_jobs(self) -> None:
        self.jobs.clear()
        self.offset_spin.setValue(1)
        self.tool_spin.setValue(1)
        self._refresh_list()
        self.gcode_view.clear()

    def _refresh_list(self) -> None:
        if not self.jobs:
            self.list_label.setText("Jobs: (none)")
            return
        lines = []
        for i, (j, off) in enumerate(self.jobs):
            rest = " rest" if getattr(j, "rest_machining", False) else ""
            adaptive = " adaptive" if getattr(j, "adaptive_stepover", False) else ""
            helical = " helix" if getattr(j, "helical_entry", False) else ""
            comp = getattr(j, "compensation", "none")
            strat = getattr(j, "strategy", "concentric")
            dwell = getattr(j, "coolant_dwell", 0.0)
            lines.append(
                f"{i+1}. {j.name} {j.operation}/{strat} T{j.tool_number} @ G{53+off} "
                f"(comp:{comp} coolant:{getattr(j, 'coolant', 'none')} dwell:{dwell:.1f}{rest}{adaptive}{helical})"
            )
        self.list_label.setText("Jobs:\n" + "\n".join(lines))

    def _generate(self) -> None:
        if not self.jobs:
            self.gcode_view.setPlainText("(Add at least one job first)")
            return
        prog = MultiSetupProgram(self.jobs, name=self.name_edit.text() or "Multi-Setup")
        gcode = prog.generate()
        self.gcode_view.setPlainText(gcode)

    def _save_gcode(self) -> None:
        """Write the current G-code preview to a file chosen by the user."""
        text = self.gcode_view.toPlainText().strip()
        if not text or text.startswith("(Add at least"):
            self.gcode_view.setPlainText("(Generate G-code first)")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save G-code",
            "program.nc",
            "G-code files (*.nc *.gcode *.tap);;All files (*)",
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text if text.endswith("\n") else text + "\n")
                self.gcode_view.append(f"\n(Saved to {path})")
            except OSError as exc:
                self.gcode_view.append(f"\n(Save failed: {exc})")

    def _save_program(self) -> None:
        """Save the current MultiSetupProgram (jobs + settings) as JSON."""
        if not self.jobs:
            self.gcode_view.setPlainText("(Add at least one job first)")
            return
        prog = MultiSetupProgram(self.jobs, name=self.name_edit.text() or "Multi-Setup")
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Program JSON",
            "program.json",
            "JSON files (*.json);;All files (*)",
        )
        if path:
            try:
                data = prog.to_dict()
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                self.gcode_view.append(f"\n(Program JSON saved to {path})")
            except OSError as exc:
                self.gcode_view.append(f"\n(Program save failed: {exc})")

    def _load_program(self) -> None:
        """Load a previously saved MultiSetupProgram JSON and restore jobs."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Program JSON",
            "",
            "JSON files (*.json);;All files (*)",
        )
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            prog = MultiSetupProgram.from_dict(data)
            self.name_edit.setText(prog.name or "Multi-Setup")
            self.jobs = [(entry[0], entry[1]) for entry in prog.entries]
            self._refresh_list()
            self.gcode_view.setPlainText(f"(Loaded program '{prog.name}' with {len(self.jobs)} jobs from {path})")
        except Exception as exc:
            self.gcode_view.setPlainText(f"(Load failed: {exc})")

    def program(self) -> Optional[MultiSetupProgram]:
        if not self.jobs:
            return None
        return MultiSetupProgram(self.jobs, name=self.name_edit.text() or "Multi-Setup")


def show_multi_setup_dialog(parent: Optional[QWidget] = None) -> Optional[MultiSetupProgram]:
    dlg = MultiSetupDialog(parent)
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.program()
    return None
