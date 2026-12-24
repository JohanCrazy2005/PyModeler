# Immediate Next Steps

Updated after implementing deeper residual visualization (volume labels + wireframe overlay preference) in the viewport.

## Just Completed
- Deeper residual visualization: ViewportWidget residual overlays now store volume estimates, generate volume labels (e.g. "1.23k mm³"), support a wireframe flag, and expose them via `get_residual_overlay_state()` and draw-batch summaries.
- Alpha is clamped to [0, 1]. Missing methods (`get_residual_overlay_state`, `get_object_material`, `clear_residual_overlays`) added so existing residual tests pass.
- MainWindow Stock Picker path passes residual volume into the overlay so the label is populated.
- New tests in `tests/test_residual_visualization.py`. All residual + visualization tests pass.

## Highest priority
1. Optional richer shop drawings and section views (true projected section geometry or better hatching / dimensioned section labels).
2. More complete feature creation dialogs and parametric rebuild wiring.
3. Optional residual wireframe toggle in the Manufacturing / View menu (UI action that calls `set_residual_wireframe`).

## After that
- Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.
- Further STEP polish (true analytic surfaces once a geometry kernel is present).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
