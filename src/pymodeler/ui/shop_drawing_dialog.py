"""Shop Drawing export dialog for PyModeler.

Provides a simple UI to export the current part (or assembly) as a DXF
shop drawing using the existing mesh-based projection / HLR / section path.
"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QVBoxLayout,
    QLabel,
)

from pymodeler.io.shop_drawing import export_part_shop_drawing_dxf


class ShopDrawingExportDialog(QDialog):
    """Dialog to configure and export a DXF shop drawing of the current part."""

    def __init__(self, part, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Export Shop Drawing (DXF)")
        self.part = part
        self.output_path: Optional[str] = None

        layout = QVBoxLayout(self)

        form = QFormLayout()

        # Output path
        path_layout = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Choose output .dxf path…")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse)
        path_layout.addWidget(self.path_edit)
        path_layout.addWidget(browse)
        form.addRow("Output DXF:", path_layout)

        # Basic options
        self.scale_edit = QLineEdit("1:1")
        form.addRow("Scale:", self.scale_edit)

        self.units_combo = QComboBox()
        self.units_combo.addItems(["mm", "inch"])
        form.addRow("Units:", self.units_combo)

        self.title_w = QDoubleSpinBox()
        self.title_w.setRange(40.0, 200.0)
        self.title_w.setValue(80.0)
        form.addRow("Title block width:", self.title_w)

        self.title_h = QDoubleSpinBox()
        self.title_h.setRange(20.0, 100.0)
        self.title_h.setValue(40.0)
        form.addRow("Title block height:", self.title_h)

        self.include_logo = QCheckBox("Include simple vector logo")
        form.addRow("", self.include_logo)

        # Optional section
        self.section_enable = QCheckBox("Include projected section")
        form.addRow("", self.section_enable)

        self.section_view = QComboBox()
        self.section_view.addItems(["front", "top", "right"])
        form.addRow("Section view:", self.section_view)

        self.section_ox = QDoubleSpinBox()
        self.section_oy = QDoubleSpinBox()
        self.section_oz = QDoubleSpinBox()
        for sp in (self.section_ox, self.section_oy, self.section_oz):
            sp.setRange(-1e4, 1e4)
            sp.setDecimals(2)
            sp.setValue(0.0)
        form.addRow("Section origin X:", self.section_ox)
        form.addRow("Section origin Y:", self.section_oy)
        form.addRow("Section origin Z:", self.section_oz)

        self.section_nx = QDoubleSpinBox()
        self.section_ny = QDoubleSpinBox()
        self.section_nz = QDoubleSpinBox()
        for sp in (self.section_nx, self.section_ny, self.section_nz):
            sp.setRange(-1.0, 1.0)
            sp.setDecimals(3)
            sp.setSingleStep(0.1)
        self.section_nx.setValue(0.0)
        self.section_ny.setValue(1.0)
        self.section_nz.setValue(0.0)
        form.addRow("Section normal X:", self.section_nx)
        form.addRow("Section normal Y:", self.section_ny)
        form.addRow("Section normal Z:", self.section_nz)

        self.hatch_section = QCheckBox("Hatch closed section loops")
        self.hatch_section.setChecked(True)
        form.addRow("", self.hatch_section)

        layout.addLayout(form)

        note = QLabel(
            "Exports a mesh-based orthographic shop drawing with optional\n"
            "plane-section projection and title block. Analytic curves require\n"
            "a geometry kernel (not yet present)."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(480, 520)

    def _browse(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Shop Drawing", "", "DXF files (*.dxf);;All files (*)"
        )
        if path:
            if not path.lower().endswith(".dxf"):
                path += ".dxf"
            self.path_edit.setText(path)

    def _accept(self) -> None:
        path = self.path_edit.text().strip()
        if not path:
            return  # stay open; user must pick a path
        self.output_path = path

        kwargs = {
            "scale": self.scale_edit.text().strip() or "1:1",
            "units": self.units_combo.currentText(),
            "title_width": float(self.title_w.value()),
            "title_height": float(self.title_h.value()),
            "include_logo": self.include_logo.isChecked(),
            "hatch_section": self.hatch_section.isChecked(),
        }

        if self.section_enable.isChecked():
            kwargs["section_origin"] = (
                float(self.section_ox.value()),
                float(self.section_oy.value()),
                float(self.section_oz.value()),
            )
            kwargs["section_normal"] = (
                float(self.section_nx.value()),
                float(self.section_ny.value()),
                float(self.section_nz.value()),
            )
            kwargs["section_view"] = self.section_view.currentText()

        try:
            export_part_shop_drawing_dxf(self.part, path, **kwargs)
            self.accept()
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Export failed", str(e))

    def get_output_path(self) -> Optional[str]:
        return self.output_path
