# Immediate Next Steps

Updated after wiring feature creation dialogs and manufacturing helpers into the MainWindow menus. Extrude, Sweep, Loft, Pattern, Revolve, Hole, Fillet, Chamfer, and Shell dialogs are now reachable from the Create menu and add schema-validated features to the current part. Joinery Rules and Nesting Preview are reachable from the Manufacturing menu.

## Just Completed
- Wired Create menu actions (Extrude / Revolve / Sweep / Loft / Pattern / Hole / Fillet / Chamfer / Shell) to the corresponding dialogs in `ui/feature_dialogs.py`.
- Handlers ensure a default sketch exists when needed, create the feature via `from_dict`/`add_feature`, and refresh the tree/scene.
- Wired Manufacturing menu entries for Joinery Rules (`JoineryRulesDialog`) and Nesting Preview (simple NestingJob from current body AABB or demo panel).
- Added `tests/test_main_window_menus.py` (skips cleanly without EGL).

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.
- Shop Drawing export dialog reachable from the Manufacturing menu (core DXF/HLR path already exists).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Title block supports configurable size/position, optional vector/raster logo, and extra fields (revision, material, drawn-by).
- Custom joinery rules can be added, edited, removed, and duplicated entirely from the UI.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH).
