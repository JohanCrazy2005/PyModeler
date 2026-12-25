# Immediate Next Steps

Updated after exposing the fastener-fit count column in the JoineryRulesDialog table.

## Just Completed
- JoineryRulesDialog table now includes a "# Fit" column that shows how many fasteners the rule can place on the remembered edge length (computed via compute_fastener_positions). Shows "—" when no edge length is known.
- Dialog test verifies the column is present and populates numeric counts when an edge length is set.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: show suitability score (or other ranking details) alongside the fastener count if useful.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
