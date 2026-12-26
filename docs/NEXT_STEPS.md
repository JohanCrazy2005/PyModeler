# Immediate Next Steps

Updated after adding closed-path support to Sweep (schema + feature + dialog).

## Just Completed
- Added optional `closed` boolean to SweepFeature (schema-validated). When true for polyline or spline paths, the generated stations return to the start point so the sweep forms a closed loop.
- SweepDialog now exposes a "Closed path" checkbox, visible only for polyline/spline (hidden for arc). get_values() includes the flag; MainWindow wires it through to SweepFeature.
- Tests cover dialog visibility/get_values and station closure for both path types.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: additional sampling controls or guide-rail closed options for Loft.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
