# Immediate Next Steps

Updated after adding closed guide-rail support to Loft (schema + feature + dialog + creation wiring).

## Just Completed
- Added optional `guide_closed` boolean to LoftFeature (schema-validated). When true, guide-rail sampling wraps continuously for intermediate stations.
- LoftDialog now exposes a "Closed guide rails" checkbox. get_values() includes the flag; MainWindow `_create_loft` now actually constructs a LoftFeature, adds it to the part, and refreshes the scene (no longer a stub).
- Tests cover dialog checkbox / get_values and feature round-trip + mesh generation with the flag.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: additional sampling controls (e.g. resample method) for Loft.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
