# Immediate Next Steps

Updated after residual wireframe menu toggle (Manufacturing → Residual wireframe).

## Just Completed
- Added checkable "Residual wireframe" action to the Manufacturing menu.
- Action calls ViewportWidget.set_residual_wireframe and persists the preference via QSettings (key mfg/residual_wireframe).
- Preference is restored on MainWindow startup (signals blocked while restoring).
- New tests in tests/test_main_window_residual_wireframe.py cover menu presence, toggle updates the overlay state, and QSettings persistence.
- Existing residual visualization tests continue to pass.

## Highest priority
1. More complete feature creation dialogs and parametric rebuild wiring.
2. Optional: true projected section geometry once a geometry kernel is present.
3. Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Richer shop drawings (true section geometry, hidden-line removal, assembly views).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
