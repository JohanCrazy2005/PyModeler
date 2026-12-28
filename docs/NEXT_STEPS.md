# Immediate Next Steps

Updated after implementing `export_assembly_shop_drawing_dxf` (previously documented and tested but missing from source). Per-instance orthographic layers (`INST_<name>_FRONT` etc.) + section layer, shared merged OCCLUSION_* HLR, explode factor respected. Tests pass (known coplanar-cube occlusion count edge case remains).

## Just Completed
- Implemented missing `export_assembly_shop_drawing_dxf` so assembly shop drawings can emit per-instance DXF layers.
- Optional `include_per_instance` flag; sections projected per instance (front view).
- Unit tests for the export pass; main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: per-instance occlusion testing (currently HLR is on the merged mesh only).
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based ray casting); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers.
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
