# Immediate Next Steps

Updated after adding multi-body residual support and residual visualization options to the Stock Picker dialog.

## Highest priority
1. Further viewport polish (actual edge highlight shader path when a real GL context is available).
2. Optional line-width spinboxes or preferences persistence (QSettings) for the View menu actions.
3. Optional deeper CAM polish (helical entry refinements, adaptive stepover, multi-setup residual awareness).

## After that
- More complete feature creation dialogs and parametric rebuild wiring.
- Better residual visualization (wireframe overlay, volume label in viewport).

## Notes
- Multi-body residual: StockPickerDialog now uses a multi-select QListWidget for machined bodies and color/alpha controls. Calls prepare_boolean_residual_overlay (single) or prepare_multi_body_residual_overlay (multiple). Successive residual computation (Boolean preferred, AABB fallback). New tests in test_stock_picker.py cover single and multi-body paths. Existing residual tests still pass.
- prepare_boolean_residual_overlay and the new multi variant accept optional color/alpha.
- All major data still validated against JSON schemas in schemas/.
