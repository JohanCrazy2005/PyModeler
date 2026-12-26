# Immediate Next Steps

Updated after adding a control-point editing helper to SweepDialog.

## Just Completed
- SweepDialog now includes a points list, Add/Remove/Clear buttons, and X/Y/Z spins for building path_points without free-text editing.
- List and status label stay in sync with the path-points text field; helper is hidden for pure arc paths.
- get_values() continues to return the parsed path_points (schema-validated). Tests in test_creation_dialogs.py cover add/remove/clear, sync, and arc visibility. Qt tests skip cleanly when system EGL libs are absent.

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
