# Immediate Next Steps

Updated after restoring the full shop_drawing.py implementation (which had been accidentally emptied) and correctly adding the title-block helper.

## Just Completed
- Restored complete shop_drawing.py from the last good commit (per-instance dimensions, occlusion HLR, silhouettes, sections, etc.).
- Restored matching test files.
- Added `_add_title_block` helper that writes a closed LWPOLYLINE border and TEXT entities (name, "PyModeler shop drawing", scale/units, date) on a TITLEBLOCK layer.
- Title block is automatically added at the end of both `export_part_shop_drawing_dxf` and `export_assembly_shop_drawing_dxf`, placed relative to existing geometry extents.
- New tests verify TITLEBLOCK layer, presence of part/assembly name and "PyModeler" text, and a closed polyline.
- All shop-drawing tests pass (29/29).
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.
- Optional title-block customization (logo, revision, material, drawn-by).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
- Title block is a simple fixed-size box; future work can make size/position configurable or add more fields.
