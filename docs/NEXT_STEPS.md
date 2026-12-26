# Immediate Next Steps

Updated after restoring a functional MainWindow shell.

## Just Completed
- Restored complete, runnable MainWindow (was a one-line placeholder).
- Implemented docks for FeatureTreeWidget and PropertyPanel, signal wiring, View menu line-path options with QSettings persistence, SketchEditorDialog, add_cube, basic create/view/manufacturing menus, and run_app entry point.
- Satisfies existing tests for feature tree binding, open-sketch, and line-path preferences (tests skip cleanly when Qt/EGL unavailable).

## Highest priority
1. Expand creation dialogs further and wire remaining feature types (Revolve, Hole, Fillet, Chamfer, Shell) into the Create menu so users can build parametric parts end-to-end from the UI.
2. Optional: true projected section geometry once a geometry kernel is present.
3. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
4. Optional: further GL polish (geometry-shader constant-width lines).
5. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
