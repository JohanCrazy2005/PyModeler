# Immediate Next Steps

Updated after adding optional simple hidden-line removal to shop-drawing orthographic projections.

## Just Completed
- Optional `hidden_line_removal` flag on `export_part_shop_drawing` (default False).
- `_is_edge_visible` + filtered `_project_edges` omit pure back-facing edges on top/front/right views using adjacent-face normals.
- Test verifies that a cube produces fewer LINE entities when HLR is enabled. Headless-safe (no Qt required for this path).

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, hidden-line removal improvements, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: more path-point / guide-rail UI for Sweep and Loft when needed.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
