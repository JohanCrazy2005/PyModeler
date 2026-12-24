# Immediate Next Steps

Updated after feature creation dialogs and parametric rebuild wiring.

## Just Completed
- SweepDialog, LoftDialog, and PatternDialog added to MainWindow.
- Create menu with Extrude… / Sweep… / Loft… / Pattern… actions.
- current_part (real Part) maintained; _ensure_default_sketch creates a rectangle sketch when needed.
- Dialog acceptance creates schema-validated feature, adds to FeatureHistory, calls Part.recompute(), and refreshes the scene mesh.
- Tests in test_creation_dialogs.py cover dialog construction and menu presence (run with offscreen Qt when display libs available).

## Highest priority
1. Wire FeatureTreeWidget + PropertyPanel into MainWindow for live editing / rollback.
2. Optional: true projected section geometry once a geometry kernel is present.
3. Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Optional deeper Boolean residual UI refinements.
- Expand creation dialogs with more parameters (twist, path points, operations, etc.).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
