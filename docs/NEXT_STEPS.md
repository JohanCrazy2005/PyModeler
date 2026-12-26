# Immediate Next Steps

Updated after restoring a fully runnable MainWindow that includes the SweepDialog control-point editing helper.

## Just Completed
- Restored complete MainWindow (feature tree + property docks, create menus, View line-path actions with QSettings persistence, Manufacturing Stock Picker, SketchEditorDialog hook).
- SweepDialog control-point helper (points list + Add/Remove/Clear + X/Y/Z spins + status label) is present and stays in sync with the path-points text field; hidden for pure arc paths.
- get_values() continues to return parsed path_points (schema-validated). Tests in test_creation_dialogs.py cover add/remove/clear, sync, and arc visibility.
- App remains runnable; Qt tests skip cleanly when system EGL libs are absent.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: closed-path option or additional sampling controls for Sweep / Loft.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
