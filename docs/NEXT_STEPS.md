# Immediate Next Steps

Updated after wiring full Create-menu feature dialogs (Extrude, Revolve, Sweep, Loft, Hole, Fillet, Chamfer, Shell, Pattern) into MainWindow and restoring FeatureHistory active/rollback helpers.

## Just Completed
- Restored complete creation dialogs expected by tests: ExtrudeDialog (expanded), SweepDialog (path type + point editor + arc/spline), LoftDialog, PatternDialog.
- Added RevolveDialog, HoleDialog, FilletDialog, ChamferDialog, ShellDialog and wired all of them into the Create menu with schema-validated feature construction + feature-tree refresh.
- Part.add_feature helper; FeatureHistory rollback_marker / set_rollback / get_active_count / active_features / recompute_meshes.
- FilletFeature / ChamferFeature.apply_to_mesh for Part.recompute modify path.
- Tests in test_creation_dialogs.py cover all new dialogs (10 passed).

## Highest priority
1. Optional deeper Boolean residual UI refinements.
2. True projected section geometry once a geometry kernel is present.
3. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
4. Optional: further GL polish (geometry-shader constant-width lines).
5. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
6. Fix pre-existing sketch-canvas RenderHint and nested-hole profile extraction failures if they block CI.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
