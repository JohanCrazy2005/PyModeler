# Immediate Next Steps

Updated after adding spline-specific controls to SweepDialog.

## Just Completed
- SweepDialog now shows a "Spline segments" spinbox (range 4–256, default 32) when Path type is set to "spline".
- get_values() returns spline_segments; MainWindow._create_sweep passes it through to SweepFeature (already supported in schema and mesh generation via CubicSpline sampling).
- Visibility toggles correctly: spline controls shown only for spline, arc controls only for arc, path points hidden for pure arcs.
- Tests in test_creation_dialogs.py cover the spline path: visibility, value round-trip. Qt tests skip cleanly when system EGL libs are absent.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: additional path sampling options or control-point editing helpers in SweepDialog.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
