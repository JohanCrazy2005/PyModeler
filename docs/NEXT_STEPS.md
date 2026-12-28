# Immediate Next Steps

Updated after adding per-instance DXF layers for assembly shop drawings (`export_assembly_shop_drawing_dxf`). Each visible instance gets its own orthographic edge layers (`INST_<name>_FRONT` etc.) plus a section layer; merged occlusion-aware HLR remains on the shared OCCLUSION_* layers. Explode factor is respected. Tests cover the new export; main branch remains runnable.

## Just Completed
- Per-instance DXF layers for multi-instance / exploded assembly shop drawings.
- Optional `include_per_instance` flag; sections projected per instance.
- Unit tests pass (pre-existing occlusion count edge case on coplanar cubes remains).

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
