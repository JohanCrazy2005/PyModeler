# Immediate Next Steps

Updated after adding optional overall dimension annotations to part shop-drawing DXF export. When include_dimensions=True (default), each orthographic view receives two linear overall dimensions (width + height of the projected AABB) on a DIMENSIONS layer.

## Just Completed
- Added get_projected_aabb / get_overall_dimensions helpers and _add_overall_dimensions for ezdxf linear dimensions.
- export_part_shop_drawing_dxf now accepts include_dimensions (default True) and writes overall dims for front/top/right.
- New tests verify cube dimensions (span 2.0) and presence/absence of DIMENSION entities.
- All shop-drawing and assembly shop-drawing tests pass (25/25).
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: per-instance overall dimensions on assembly shop drawings (currently only on part export).
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
