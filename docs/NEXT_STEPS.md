# Immediate Next Steps

Updated after improving projected section geometry by chaining face-clip intersection segments into continuous polylines (`src/pymodeler/io/shop_drawing.py`). DXF export now emits LWPOLYLINE entities for section views. Tests cover cube mid-plane chaining into a closed quadrilateral.

## Just Completed
- `chain_section_segments` connects raw face-clip segments whose endpoints lie within tolerance into continuous polylines (closed loops drop the duplicated point).
- `project_section_polylines` projects the chained results.
- Shop-drawing summary and JSON export now include `section_polyline_count` and `section_polylines` / `section_polylines_projected`.
- DXF multi-view export prefers `add_lwpolyline` for section layers (falls back to lines if chaining yields nothing).
- Unit tests in `tests/test_shop_drawing.py` pass (including new cube chaining test); main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: improved occlusion-aware HLR and assembly views for richer shop drawings.
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
