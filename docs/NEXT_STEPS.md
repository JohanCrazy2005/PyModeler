# Immediate Next Steps

Updated after fixing sketch-canvas RenderHint and nested-hole profile extraction.

## Just Completed
- Fixed SketchCanvasWidget.setRenderHint: use QPainter.RenderHint.Antialiasing (was invalid self.RenderHint).
- Rewrote extract_simple_profiles to detect all closed line loops and nest contained polygons as holes on the outer profile (holes list of point lists). Matches existing tests for outer area 100 + hole area 16.
- Tests: test_profile_extraction_nested_holes and test_extrude_with_nested_holes pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
5. Optional: arc-into-loop discretization for extract_simple_profiles (test_profile_extraction_arc_joined_into_loop still expects >8 points).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
