# Immediate Next Steps

Updated after wiring Revolve and Hole creation dialogs into the Create menu.

## Just Completed
- Expanded MainWindow Create menu with parametric dialogs for Extrude, Revolve, Hole, Sweep, Loft, and Pattern.
- RevolveDialog and HoleDialog fully implemented (angle/segments/symmetric/operation; diameter/depth/extent/operation) and wired so accepted values create schema-validated features via Part.add_feature.
- Added Part.add_feature helper. New tests in test_revolve_hole_dialogs.py cover dialogs, round-trips, and menu methods.
- Existing creation-dialog tests continue to pass (or skip cleanly without Qt/EGL).

## Highest priority
1. Wire remaining feature types (Fillet, Chamfer, Shell) into the Create menu with corresponding dialogs.
2. Optional: true projected section geometry once a geometry kernel is present.
3. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
4. Optional: further GL polish (geometry-shader constant-width lines).
5. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
