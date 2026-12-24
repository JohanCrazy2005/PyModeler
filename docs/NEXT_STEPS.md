# Immediate Next Steps

Updated after residual wireframe menu toggle.

## Just Completed
- Optional residual wireframe toggle in the Manufacturing menu.
- Checkable action "Residual wireframe" calls `ViewportWidget.set_residual_wireframe`.
- Preference stored on the viewport (`residual_wireframe_pref`) so new overlays inherit the setting; existing overlays update immediately.
- QSettings persistence under `view/residual_wireframe` (load on startup, save on toggle).
- Tests in `test_main_window_residual_wireframe.py` cover menu presence, toggle → overlay state, inheritance for new overlays, and QSettings restore.

## Highest priority
1. More complete feature creation dialogs and parametric rebuild wiring.
2. Optional: true projected section geometry once a geometry kernel is present.
3. Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Optional deeper Boolean residual UI refinements.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
