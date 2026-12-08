"""Main application window for PyModeler.

Minimal but complete enough to remain runnable, with Manufacturing menu
exposing toolpath, multi-setup, and branched flat-pattern actions.
"""

from __future__ import annotations

import sys
from typing import Optional

from PyQt6.QtWidgets import QApplication, QMainWindow, QMenuBar, QMessageBox, QWidget

from pymodeler.core.toolpath import ToolpathJob, MultiSetupProgram, create_rough_finish_pair
from pymodeler.ui.toolpath_preview import show_toolpath_preview
from pymodeler.ui.multi_setup_dialog import MultiSetupDialog
from pymodeler.ui.branched_flat_pattern_dialog import BranchedFlatPatternDialog
from pymodeler.render.viewport import ViewportWidget


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyModeler")
        self.resize(1200, 800)
        self.viewport = ViewportWidget()
        self.setCentralWidget(self.viewport)

        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction("E&xit", self.close)

        mfg = menubar.addMenu("&Manufacturing")
        mfg.addAction("Toolpath Preview…", self.show_toolpath_preview)
        mfg.addAction("Multi-Setup Program…", self.show_multi_setup)
        mfg.addAction("Rough + Finish Pair…", self.show_rough_finish)
        mfg.addAction("Branched Flat Pattern…", self.show_branched_flat_pattern)

    def show_toolpath_preview(self) -> None:
        job = ToolpathJob(
            operation="pocket",
            width=50,
            height=30,
            depth=5,
            tool_diameter=6,
            strategy="concentric",
            name="Sample Pocket",
        )
        show_toolpath_preview(job, parent=self, viewport=self.viewport)

    def show_multi_setup(self) -> None:
        dlg = MultiSetupDialog(self)
        dlg.exec()

    def show_rough_finish(self) -> None:
        rough, finish = create_rough_finish_pair(60, 40, 8, name_prefix="Sample")
        prog = MultiSetupProgram(
            [(rough, 1, "Roughing"), (finish, 1, "Finishing")],
            name="Rough+Finish Demo",
        )
        prog.generate()
        QMessageBox.information(
            self,
            "Rough + Finish",
            f"Generated program with tool change.\nEstimated length: {prog.estimated_length:.1f}\n\nFirst lines:\n"
            + "\n".join(prog.gcode.splitlines()[:12]),
        )

    def show_branched_flat_pattern(self) -> None:
        dlg = BranchedFlatPatternDialog(self)
        dlg.exec()


def run_app() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(run_app())
