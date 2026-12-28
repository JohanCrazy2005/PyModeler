# Immediate Next Steps

Updated after adding occlusion-aware HLR for shop drawings (`src/pymodeler/io/shop_drawing.py`). Edge samples are ray-cast from a distant camera; hits closer than the sample mark the edge occluded. New helpers `get_occlusion_aware_visible_edges` / `get_occlusion_aware_hidden_edges` feed summary, JSON export, and extra DXF layers (`OCCLUSION_VISIBLE_*`, `OCCLUSION_HIDDEN_*`). Tests confirm cube behavior is unchanged and a rear cube is correctly hidden.

## Just Completed
- Occlusion-aware refinement of the simple front-facing HLR via trimesh ray casting (falls back cleanly if unavailable).
- Summary / export / DXF now expose both the original and occlusion-aware classifications.
- Unit tests in `tests/test_shop_drawing.py` pass (including new occlusion cases); main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: assembly views for richer shop drawings.
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based ray casting); not a full analytic hidden-line removal.
