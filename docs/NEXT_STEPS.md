# Immediate Next Steps

Updated after restoring and completing the shop-drawing DXF exporter (including the optional hidden-line removal path that was previously truncated).

## Just Completed
- Restored `shop_drawing_summary` and `export_part_shop_drawing` in `src/pymodeler/io/shop_drawing.py` (the main functions had been lost while the HLR helpers were added).
- Optional `hidden_line_removal` flag (default False) is now wired through to `_project_edges` / `_is_edge_visible`.
- Simple orthographic HLR: edges whose adjacent faces are all back-facing relative to the view are omitted.
- New test `test_export_part_shop_drawing_hidden_line_removal_reduces_lines` confirms a cube yields fewer EDGES-layer LINE entities when HLR is enabled.
- All existing shop-drawing tests pass (title block, section hatching, centerlines, sheet border, isometric, units, etc.). Headless-safe.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: more path-point / guide-rail UI for Sweep and Loft when needed.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
