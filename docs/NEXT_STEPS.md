# Immediate Next Steps

Updated after adding QSettings persistence for View menu line-path preferences.

## Highest priority
1. Further viewport polish (actual edge highlight shader path when a real GL context is available).
2. Optional deeper CAM polish (helical entry refinements, adaptive stepover, multi-setup residual awareness).
3. Optional line-width spinboxes in a preferences dialog (beyond the current QInputDialog).

## After that
- More complete feature creation dialogs and parametric rebuild wiring.
- Better residual visualization (wireframe overlay, volume label in viewport).

## Notes
- QSettings persistence: MainWindow loads screen-space / edge-thickness / highlight-edges / line widths from QSettings("PyModeler", "PyModeler") on startup and writes them on every View menu change. Checkable actions are synced without recursive saves. New test in test_main_window_line_path.py covers restore cycle.
- Multi-body residual and color/alpha options in Stock Picker remain available.
- All major data still validated against JSON schemas in schemas/.
