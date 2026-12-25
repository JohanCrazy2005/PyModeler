# Immediate Next Steps

Updated after implementing real open-polyline, face-loop, and unique-edge chaining extractors used by Contour Flange and manufacturing helpers.

## Just Completed
- Replaced stub extractors in core/sketch.py with working implementations:
  - extract_open_polyline (plane-aware open line chains, optional entity_ids filter)
  - extract_polyline_from_mesh_edges (chains selected unique edges)
  - extract_face_loop_polyline (face boundary, open/closed, break_edge rotation)
  - find_face_edge_index (maps unique edge index to sequential face edge)
  - plane_from_face and circle_from_3points helpers
- extract_profile_segments now returns actual line segments from closed profiles (polygon + approximated circles).
- Re-exported extract_unique_edges from render/viewport.py so existing tests import cleanly.
- All tests in test_extract_open_polyline.py pass.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: deeper Boolean residual UI refinements.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further GL polish (geometry-shader constant-width lines, multi-pass edge colors for selection vs base).
5. Improve nested-hole / arc-joined profile extraction for Extrude (currently basic polygon + full-circle detection).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.
- Deeper joinery integration (auto-suggest material from selected faces / edge attributes).
- Sketch-driven profile toolpaths that emit G02/G03 for native arc entities.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
