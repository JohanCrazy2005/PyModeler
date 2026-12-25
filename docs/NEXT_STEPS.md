# Immediate Next Steps

Updated after using selected edge length to rank joinery rules by spacing suitability.

## Just Completed
- Enhanced JoineryRules.suggest() to accept optional edge_length and rank (or filter) rules by how many fasteners fit using spacing + edge_distance.
- JoineryRulesDialog now remembers the last selected edge length from “Auto from selection” and passes it to suggest so the table is ordered by suitability.
- New test covers ranking and filtering behaviour on short vs long edges.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: expose the suitability score or fastener-count column in the JoineryRulesDialog table.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
