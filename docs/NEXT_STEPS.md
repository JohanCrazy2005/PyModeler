# Immediate Next Steps

Updated after implementing PreferencesDialog with line-width spinboxes (replacing reliance on QInputDialog for the same settings).

## Just Completed
- PreferencesDialog (PyQt6) with QDoubleSpinBox for base line width and highlight line width. Wired into View → Preferences…. Applies to ViewportWidget and persists via QSettings. Tests in `tests/test_preferences_dialog.py`.
- Existing QInputDialog menu actions retained for compatibility.
- All previous line-path and CAM tests remain valid.

## Highest priority
1. Optional richer shop drawings and section views.
2. Optional deeper residual visualization (wireframe overlay, volume label in viewport).
3. More complete feature creation dialogs and parametric rebuild wiring.

## After that
- Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.
- Further STEP polish (true analytic surfaces once a geometry kernel is present).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
