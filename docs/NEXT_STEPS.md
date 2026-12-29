# Immediate Next Steps

Updated after making title-block size and absolute position configurable on the DXF shop-drawing exporters.

## Just Completed
- Added optional `title_width`, `title_height`, `title_x`, and `title_y` parameters to both `export_part_shop_drawing_dxf` and `export_assembly_shop_drawing_dxf`.
- These are forwarded to `_add_title_block`. When `title_x`/`title_y` are supplied the block is placed with its bottom-left at the given absolute coordinates; otherwise the previous auto-placement to the right of geometry is used.
- Default size remains 80 × 40 so existing callers are unaffected.
- Added a focused test that verifies the polyline extents match the requested size and position.
- All title-block related tests pass.
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.
- Optional title-block logo / image support (ezdxf IMAGE or simple vector logo).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
- Title block size and absolute position are now configurable; default auto-placement is unchanged. Extra fields remain fully supported.
