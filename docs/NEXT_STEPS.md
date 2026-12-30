# Immediate Next Steps

Updated after restoring feature creation dialogs and wiring them into the MainWindow Create menu. Extrude, Sweep, Loft, Pattern, Revolve, Hole, Fillet, Chamfer, and Shell dialogs live in `ui/feature_dialogs.py`, are re-exported from `main_window`, and create schema-validated features on the current part.

## Just Completed
- Added `src/pymodeler/ui/feature_dialogs.py` with full creation dialogs (path-type controls, point editor, guide rails, end-condition stubs).
- ExtrudeDialog supports both feature-mode `get_values()` and legacy mesh-extrude `get_distance()` / `get_direction()`.
- MainWindow Create menu now lists Extrude / Revolve / Sweep / Loft / Pattern / Hole / Fillet / Chamfer / Shell; corresponding `_create_*` handlers add features and refresh the tree/scene.
- All creation-dialog and app smoke tests pass (17 tests).

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.
- Wire Manufacturing menu entries for Joinery Rules / Nesting / Shop Drawing export dialogs if not already reachable from the UI.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Title block supports configurable size/position, optional vector/raster logo, and extra fields (revision, material, drawn-by).
- Custom joinery rules can be added, edited, removed, and duplicated entirely from the UI.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH).
