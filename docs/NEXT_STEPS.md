# Immediate Next Steps

Updated after adding optional per-instance overall dimension annotations to assembly shop-drawing DXF export. When include_per_instance=True and include_dimensions=True (default), each orthographic view of each instance receives two linear overall dimensions on an INST_N_DIMENSIONS layer. The merged assembly also receives overall dimensions on the shared DIMENSIONS layer.

## Just Completed
- export_assembly_shop_drawing_dxf now accepts include_dimensions (default True).
- Per-instance overall AABB dimensions are written to INST_*_DIMENSIONS layers.
- Merged assembly overall dimensions are written to the DIMENSIONS layer.
- New tests verify presence of DIMENSION entities and the INST_*_DIMENSIONS layers, plus suppression when include_dimensions=False.
- All assembly and part shop-drawing tests pass (27/27).
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
