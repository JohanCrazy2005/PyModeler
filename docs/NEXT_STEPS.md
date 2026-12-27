# Immediate Next Steps

Updated after implementing silhouette / outline edge detection for orthographic shop drawings. Code lives in `src/pymodeler/io/shop_drawing.py` with tests in `tests/test_shop_drawing.py`. All mesh-based; true analytic sections still require a geometry kernel.

## Just Completed
- Silhouette edge detection (`get_silhouette_edges`, `_project_silhouette_edges`) for front/top/right orthographic views.
- Classic opposite-sign normal test plus pure profile edges (both faces edge-on to view direction).
- `shop_drawing_summary`, `export_part_shop_drawing`, and `export_part_shop_drawing_dxf` now include silhouette counts and dedicated SILHOUETTE_* layers.
- Unit tests cover cube silhouettes (exactly 4 per view); main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice remains mesh face-clip approximation only).
2. Optional: further GL polish (geometry-shader constant-width lines).
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
4. Optional: improved HLR / hidden-line classification and assembly views for richer shop drawings.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
