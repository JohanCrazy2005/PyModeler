# Immediate Next Steps

Updated after adding exploded-view support for assembly shop drawings (`explode_factor` on `shop_drawing_summary_assembly` / `export_assembly_shop_drawing`, plus `_explode_meshes`). Instances are offset from the assembly centroid; tests cover basic offset and export. Main branch remains runnable.

## Just Completed
- Exploded assembly shop-drawing views: optional factor offsets world-space instance meshes away from the centroid before projection / HLR.
- Summary and JSON export accept `explode_factor`.
- Unit tests pass; main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: per-instance section cuts or DXF layers for exploded / multi-instance views.
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based ray casting); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views currently produce a single merged projection (optionally exploded); per-instance layering in DXF is a possible follow-up.
