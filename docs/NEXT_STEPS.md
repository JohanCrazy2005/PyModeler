# Immediate Next Steps

Updated after expanding Sweep/Pattern/Loft creation dialogs with additional parameters.

## Just Completed
- SweepDialog: twist, direction, path_points, segments, operation, arc radius/sweep angle.
- PatternDialog: pattern_type (linear/circular/rectangular/path), direction, count_y/spacing_y, angle, path_points, orient_to_path, operation.
- LoftDialog: start_offset and operation.
- Create handlers wire all new fields into SweepFeature / PatternFeature / LoftFeature (schema-validated).
- Expanded tests in test_creation_dialogs.py.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.
3. Optional: deeper Boolean residual UI refinements.
4. Expand ExtrudeDialog with more parameters (operations, etc.).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
- More path-point / guide-rail UI for Sweep and Loft when needed.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
