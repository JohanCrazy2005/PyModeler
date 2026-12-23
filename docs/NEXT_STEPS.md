# Immediate Next Steps

Updated after implementing optional stock picker dialog in MainWindow.

## Highest priority
1. Further viewport polish (edge highlight shaders when GL context available, screen-space line width).
2. Additional line-path visual options (edge thickness by selection).
3. Optional deeper Boolean residual UI (stock model picker refinements, multi-body support).

## After that
- Deeper CAM polish (helical entry, adaptive stepover refinements, multi-setup residual awareness).
- More complete feature creation dialogs and parametric rebuild wiring.

## Notes
- Stock picker dialog: Manufacturing → Stock Picker… opens StockPickerDialog that uses `list_stock_mesh_candidates` (prefers names containing "stock") and `prepare_boolean_residual_overlay`. On accept it adds the residual mesh as a viewport overlay and updates the status bar. Headless-testable. New tests in test_stock_picker.py.
- Restored a functional MainWindow (was PLACEHOLDER_FIX) with scene, multi-part list, feature tree + property panel docks, create/assembly/manufacturing menus, status bar units, and basic create actions so existing tests pass.
- All major data still validated against JSON schemas in schemas/.
