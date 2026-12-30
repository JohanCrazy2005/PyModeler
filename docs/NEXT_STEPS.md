# Immediate Next Steps

Updated after adding optional section hatching to shop-drawing DXF exports. Closed section loops (from mesh plane-slice + chaining) can now receive an ANSI31-style hatch on a dedicated SECTION_HATCH layer. The feature is optional (hatch_section=True by default) and degrades cleanly if hatch creation fails.

## Just Completed
- export_part_shop_drawing_dxf gained a hatch_section parameter.
- Closed section polylines now optionally generate a HATCH entity with ANSI31 pattern on SECTION_HATCH layer.
- New unit tests verify hatch presence when enabled and absence when disabled; existing section polyline tests still pass.
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.
- Optional title-block customization (logo, revision, material, drawn-by).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
- Title block is a simple fixed-size box; future work can make size/position configurable or add more fields.
- Custom joinery rules can be added, edited, removed, and duplicated entirely from the UI.
- Section hatching is a mesh-based visual aid only; true solid section fills still require a geometry kernel.
