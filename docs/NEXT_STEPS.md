# Immediate Next Steps

Updated after adding a basic "Add Rule…" UI action to the Joinery Rules dialog. Users can now create custom schema-validated joinery rules (name, joint type, thickness range, fastener diameter, spacing, edge distance, strength) without leaving the application. The new rule is added to the in-memory store and the suggestion table refreshes.

## Just Completed
- JoineryRulesDialog gained an "Add Rule…" button that opens a form dialog.
- Form fields map directly to the joinery rule schema; add_rule performs validation.
- Success/error feedback via QMessageBox; table refreshes on success.
- Dialog instantiation test updated to assert presence of _add_rule.
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful (edit/remove now candidates).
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
- Custom joinery rules added via UI are immediately available for suggestion and hole generation.
