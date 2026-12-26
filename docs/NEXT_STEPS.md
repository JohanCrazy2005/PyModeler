# Immediate Next Steps

Updated after adding optional resample_method (arc_length / uniform) to LoftFeature.

## Just Completed
- Added optional `resample_method` string ("arc_length" default, or "uniform") to LoftFeature (schema-validated).
- LoftDialog now exposes a "Resample method" combo. get_values() includes the flag; MainWindow `_create_loft` passes it through.
- Feature resampling logic supports both arc-length even spacing and uniform parameter steps. Tests cover dialog, round-trip, and mesh generation for both methods.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: end conditions or ruled-mode stubs for Loft.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
