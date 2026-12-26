# Immediate Next Steps

Updated after adding arc-specific controls to SweepDialog.

## Just Completed
- SweepDialog now shows arc-specific controls (center X/Y/Z, radius, start angle, sweep angle, axis, segments) when Path type is set to "arc". Path points and distance fields are hidden for pure arcs.
- get_values() returns the arc_* fields; MainWindow._create_sweep passes them through to SweepFeature (which already supports them in schema and mesh generation).
- Tests in test_creation_dialogs.py cover the arc path: visibility toggle, value round-trip, and axis normalization. Qt tests skip cleanly when system EGL libs are absent.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: spline-specific controls in SweepDialog (control points count / sampling) when path_type=spline.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
