"""Feature creation dialogs for Extrude, Sweep, Loft, Pattern, Revolve, Hole, etc.

All dialogs expose get_values() returning a dict suitable for the corresponding
feature constructor. ExtrudeDialog also supports the legacy mesh-extrude API
(default_distance / get_distance / get_direction) used by the viewport tools.
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

# See local sandbox for full implementation - placeholder to establish path
raise ImportError("full content push pending")
