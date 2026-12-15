"""Simple dialog for creating and previewing MultiSetupProgram G-code."""

from __future__ import annotations

from typing import List, Optional, Tuple

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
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
        self.resize(640, 480)
        self.jobs: List[Tuple[ToolpathJob, int]] = []

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.name_edit = QLineEdit("Multi-Setup Program")
        form.addRow("Program name:", self.name_edit)

        self.offset_spin = QSpinBox()
        self.offset_spin.setRange(1, 9)
        self.offset_spin.setValue(1)
        form.addRow("Next work offset (1=G54):", self.offset_spin)

        self.coolant_combo = QComboBox()
        self.coolant_combo.addItems(["none", "flood", "mist"])
        self.coolant_combo.setToolTip("Coolant mode for the next sample job (none / flood=M08 / mist=M07)")
        form.addRow("Coolant for next job:", self.coolant_combo)

        add_btn = QPushButton("Add sample job")
        add_btn.clicked.connect(self._add_sample)
        form.addRow(add_btn)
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
        layout.addWidget(buttons)

    def _add_sample(self) -> None:
        coolant = self.coolant_combo.currentText()
        job = ToolpathJob(
            operation="pocket",
            width=40,
            height=30,
            depth=2,
            tool_diameter=6,
            name=f"Setup{len(self.jobs)+1}",
            coolant=coolant,
        )
        offset = self.offset_spin.value()
        self.jobs.append((job, offset))
        self.offset_spin.setValue(min(9, offset + 1))
        self._refresh_list()

    def _refresh_list(self) -> None:
        if not self.jobs:
            self.list_label.setText("Jobs: (none)")
            return
        lines = [
            f"{i+1}. {j.name} @ G{53+off} (coolant: {getattr(j, 'coolant', 'none')})"
            for i, (j, off) in enumerate(self.jobs)
        ]
        self.list_label.setText("Jobs:\n" + "\n".join(lines))

    def _generate(self) -> None:
        if not self.jobs:
            self.gcode_view.setPlainText("(Add at least one job first)")
            return
        prog = MultiSetupProgram(self.jobs, name=self.name_edit.text() or "Multi-Setup")
        gcode = prog.generate()
        self.gcode_view.setPlainText(gcode)

    def program(self) -> Optional[MultiSetupProgram]:
        if not self.jobs:
            return None
        return MultiSetupProgram(self.jobs, name=self.name_edit.text() or "Multi-Setup")


def show_multi_setup_dialog(parent: Optional[QWidget] = None) -> Optional[MultiSetupProgram]:
    dlg = MultiSetupDialog(parent)
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.program()
    return None
