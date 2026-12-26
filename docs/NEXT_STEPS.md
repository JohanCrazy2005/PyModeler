# Immediate Next Steps

Updated after adding ruled mode and end-condition stubs to LoftFeature.

## Just Completed
- Completed the previously claimed `resample_method` ("arc_length" / "uniform") on LoftFeature (schema, class, dialog combo, MainWindow pass-through, resampling logic, tests).
- Added optional `ruled` boolean (forces straight-line connections, effective sections=1).
- Added stub `start_condition` / `end_condition` ("free" / "tangent" / "curvature") stored and schema-validated; mild placeholder bias in intermediate stations.
- LoftDialog exposes ruled checkbox + condition combos; get_values and creation handler wired. Tests cover dialog, round-trip, and mesh differences.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
