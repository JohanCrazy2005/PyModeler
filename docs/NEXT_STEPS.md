# Immediate Next Steps

Updated after wiring line-path visual options into the MainWindow View menu.

## Highest priority
1. Optional deeper Boolean residual UI (stock model picker refinements, multi-body support, better residual visualization options).
2. Further viewport polish (actual edge highlight shader path when a real GL context is available).
3. Optional line-width spinboxes or preferences persistence (QSettings) for the new View menu actions.

## After that
- Deeper CAM polish (helical entry, adaptive stepover refinements, multi-setup residual awareness).
- More complete feature creation dialogs and parametric rebuild wiring.

## Notes
- View menu wiring: MainWindow View menu now has checkable actions for "Screen-space line width", "Edge thickness by selection", and "Highlight edges", plus dialogs for setting base/highlight line widths. Toggles call the corresponding ViewportWidget setters and update the status bar. Headless-testable. New tests in test_main_window_line_path.py. Existing stock-picker and viewport line-path tests still pass.
- Line-path options: ViewportWidget exposes set_line_width, set_highlight_line_width, set_screen_space_line_width, set_edge_thickness_by_selection, and set_highlight_edges. get_line_batch_summary reports the values. Selected objects get thicker edges when edge_thickness_by_selection is on.
- Stock picker dialog: Manufacturing → Stock Picker… opens StockPickerDialog that uses `list_stock_mesh_candidates` and `prepare_boolean_residual_overlay`.
- All major data still validated against JSON schemas in schemas/.
