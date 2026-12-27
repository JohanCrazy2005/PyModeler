# Immediate Next Steps

Updated after restoring a working Sketch module (with arc discretization + nested-hole profile extraction) and completing missing FeatureHistory helpers.

## Just Completed
- Restored full Sketch class from clean history (previous main had a non-functional placeholder).
- Implemented extract_simple_profiles with:
  - Closed-loop detection from lines and arcs.
  - Arc discretization into intermediate polyline points (satisfies >8 points expectation).
  - Nested-hole assignment (outer area 100 + hole area 16).
  - Near-full arcs become circle profiles.
- Upgraded extract_open_polyline to walk open chains and apply sketch-plane transform.
- Added FeatureHistory helpers: add_extrude, add_hole, get_extrude_features, get_active_count, active_features (returns dicts), recompute_meshes (accepts sketches + parameters).
- Core tests for profile extraction, feature history, and basic part recompute pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present.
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
