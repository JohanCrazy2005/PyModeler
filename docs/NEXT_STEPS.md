# Immediate Next Steps

Updated after adding path-point and guide-rail UI to the Sweep and Loft creation dialogs.

## Just Completed
- SweepDialog now exposes Path type (polyline/arc/spline) and a Path points text field (semicolon-separated "x,y,z; ..."). Values are parsed and passed to SweepFeature.
- LoftDialog now exposes a Guide rails text field (rails separated by "|", points by ";"). Parsed into the guide_rails list expected by LoftFeature.
- Creation methods in MainWindow wire the new parameters through. Existing schema validation still applies.
- Tests in test_creation_dialogs.py updated to cover the new fields and a path_points round-trip. Qt tests skip cleanly when system EGL libs are absent.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: arc-specific controls in SweepDialog (center, radius, sweep angle) when path_type=arc.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
