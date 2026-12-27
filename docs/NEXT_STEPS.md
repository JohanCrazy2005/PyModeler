# Immediate Next Steps

Updated after implementing functional shop-drawing isometric edge projection (30° transform, cube → 12 lines) and mesh face-clip section slices (mid-plane by default). Code lives in `src/pymodeler/io/shop_drawing.py` with tests in `tests/test_shop_drawing.py`. Docs previously described these features; the implementation is now present and tested.

## Just Completed
- Shop drawings: `_iso_project` + `_project_iso_edges` project unique mesh edges with classic 30° isometric (x' = (x − z)·cos 30°, y' = y + (x + z)·sin 30°). Cube yields exactly 12 projected lines.
- `slice_mesh_with_plane` computes face-clip intersection segments against a plane (default mid-plane of AABB along longest axis). Section views can draw real mid-plane geometry.
- `shop_drawing_summary` and `export_part_shop_drawing` return structured data (and optional JSON). All validated by new unit tests.
- Main branch remains runnable; headless tests pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice is mesh face-clip approximation only).
2. Optional: richer shop drawings (improved HLR / silhouettes, assembly views, true analytic sections).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
