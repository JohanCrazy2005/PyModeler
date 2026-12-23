# Immediate Next Steps

Updated after implementing line-path visual options (edge thickness by selection, screen-space line width preference) in ViewportWidget.

## Highest priority
1. Optional deeper Boolean residual UI (stock model picker refinements, multi-body support, better residual visualization options).
2. Wire the new line-width / highlight options into MainWindow View menu (so users can toggle screen-space width and edge thickness).
3. Further viewport polish (actual edge highlight shader path when a real GL context is available).

## After that
- Deeper CAM polish (helical entry, adaptive stepover refinements, multi-setup residual awareness).
- More complete feature creation dialogs and parametric rebuild wiring.

## Notes
- Line-path options: ViewportWidget now exposes set_line_width, set_highlight_line_width, set_screen_space_line_width, set_edge_thickness_by_selection, and set_highlight_edges. get_line_batch_summary reports edge_count, highlight_edge_count, line_width, highlight_line_width, screen_space_line_width, and edge_thickness_by_selection. Selected objects automatically get thicker edges when edge_thickness_by_selection is on. Headless-testable. New tests in test_viewport_line_path.py. Existing draw-path tests still pass.
- Stock picker dialog: Manufacturing → Stock Picker… opens StockPickerDialog that uses `list_stock_mesh_candidates` (prefers names containing "stock") and `prepare_boolean_residual_overlay`. On accept it adds the residual mesh as a viewport overlay and updates the status bar. Headless-testable. New tests in test_stock_picker.py.
- Restored a functional MainWindow (was PLACEHOLDER_FIX) with scene, multi-part list, feature tree + property panel docks, create/assembly/manufacturing menus, status bar units, and basic create actions so existing tests pass.
- All major data still validated against JSON schemas in schemas/.
