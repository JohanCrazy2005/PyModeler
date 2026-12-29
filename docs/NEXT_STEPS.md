# Immediate Next Steps

Updated after adding optional per-instance silhouette layers in assembly shop-drawing DXF export. When include_per_instance=True, each instance now emits INST_*_SILHOUETTE_* layers (mesh normal-based profile edges) in addition to the existing orthographic and occlusion layers.

## Just Completed
- Restored / completed the shop_drawing module with full projection, silhouette, simple + occlusion-aware HLR, section chaining, and multi-view DXF export.
- Added per-instance silhouette layers (INST_*_SILHOUETTE_FRONT/TOP/RIGHT) to export_assembly_shop_drawing_dxf.
- All shop-drawing and assembly shop-drawing tests pass (22/22).
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: further per-instance refinements (e.g. dimension annotations on shop drawings) if useful.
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
