# Immediate Next Steps

Updated after adding a Duplicate Rule action to the Joinery Rules dialog. Users can now select a rule and create an independent copy with an auto-generated unique name ("(copy)" suffix, numbered if needed). The new rule is added via JoineryRules.add_rule (schema-validated) and the suggestion table refreshes.

## Just Completed
- JoineryRulesDialog gained a "Duplicate Rule" button.
- Duplication deep-copies the selected rule, assigns a unique name, strips the old id, and calls add_rule.
- Dialog instantiation test updated to assert presence of _duplicate_rule; new unit test verifies the store grows and a "(copy)" name appears.
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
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
