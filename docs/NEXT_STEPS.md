# Immediate Next Steps

Updated after adding assembly views for shop drawings (`shop_drawing_summary_assembly`, `export_assembly_shop_drawing`). Visible instances are transformed into world space, merged, and then projected / classified with the existing HLR + occlusion-aware ray-cast path. Tests in `tests/test_assembly_shop_drawing.py` cover basic transforms, merging, summary counts, and JSON export.

## Just Completed
- Assembly shop-drawing support: world-space transformed instance meshes, merged Mesh for silhouette / simple HLR / occlusion-aware HLR.
- Summary and JSON export for assemblies.
- Unit tests pass; main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: richer assembly views (per-instance section cuts, exploded views, or exploded-view DXF layers).
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based ray casting); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views currently produce a single merged projection; per-instance layering in DXF is a possible follow-up.
