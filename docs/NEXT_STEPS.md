# Immediate Next Steps

Updated after adding optional per-instance occlusion testing in assembly shop-drawing DXF export. Edges of each instance are now classified as visible/hidden by ray-casting against the merged assembly scene (not just self-occlusion). Shared merged OCCLUSION_* layers remain; new INST_*_OCCLUSION_VISIBLE_* / INST_*_OCCLUSION_HIDDEN_* layers are emitted when include_per_instance=True.

## Just Completed
- Added `get_occlusion_aware_visible_edges_against` / `get_occlusion_aware_hidden_edges_against` helpers.
- Assembly DXF export now emits per-instance occlusion-aware HLR layers against the merged scene.
- Extended unit test to assert the new layers appear; main branch remains runnable.
- Known coplanar-cube occlusion count edge case (summary test) is unchanged.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: further per-instance refinements (e.g. silhouette layers per instance) if useful.
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based ray casting); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including occlusion).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
