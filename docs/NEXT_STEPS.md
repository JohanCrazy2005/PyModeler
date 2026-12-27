# Immediate Next Steps

Updated after restoring Sketch module and completing arc-into-loop discretization + nested-hole profile extraction.

## Just Completed
- Restored full Sketch class (previous commit had accidentally replaced sketch.py with a placeholder).
- Rewrote extract_simple_profiles:
  - Detects all closed loops from lines and arcs.
  - Discretizes arcs that join existing points into intermediate polyline points (satisfies test_profile_extraction_arc_joined_into_loop expecting >8 points).
  - Nests contained polygons as holes on the smallest outer profile (holes list of point lists). Matches outer area 100 + hole area 16.
  - Near-full arcs and pure circles become circle profiles.
- Tests: test_profile_extraction_nested_holes, test_profile_extraction_arc_joined_into_loop, and test_profile_extraction_arc_near_circle pass.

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
