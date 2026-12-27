# Immediate Next Steps

Updated after implementing orthographic projections and multi-view DXF export for shop drawings. Code lives in `src/pymodeler/io/shop_drawing.py` with tests in `tests/test_shop_drawing.py`. All mesh-based; true analytic sections still require a geometry kernel.

## Just Completed
- Orthographic projections (`_ortho_project`, `_project_ortho_edges`) for front (XY), top (XZ), and right (YZ) views of unique mesh edges.
- `project_section_segments` projects 3D face-clip section segments into the same views (and isometric).
- `shop_drawing_summary` and `export_part_shop_drawing` now include ortho edge counts and projected section data.
- `export_part_shop_drawing_dxf` writes a practical multi-view DXF (layers: ISO, FRONT, TOP, RIGHT, SECTION_*) via ezdxf.
- Unit tests cover all new paths; main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice remains mesh face-clip approximation only).
2. Optional: further GL polish (geometry-shader constant-width lines).
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
4. Optional: improved HLR / silhouettes and assembly views for richer shop drawings.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
