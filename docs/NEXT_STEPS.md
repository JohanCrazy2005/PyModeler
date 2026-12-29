# Immediate Next Steps

Updated after exposing title-block customization (scale, units, extra fields) on the DXF shop-drawing exporters.

## Just Completed
- Exposed optional `scale`, `units`, and `extra_fields` parameters on both `export_part_shop_drawing_dxf` and `export_assembly_shop_drawing_dxf`.
- These are forwarded to the existing `_add_title_block` helper so callers can supply revision, material, drawn-by, etc.
- Added a focused test that verifies the custom scale/units and extra fields appear as TEXT entities on the TITLEBLOCK layer.
- All title-block related tests pass.
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.
- Optional title-block logo / image support or configurable block size/position.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
- Title block is a simple fixed-size box; size/position can be made configurable later. Extra fields are now fully supported.
