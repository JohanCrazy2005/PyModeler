# Immediate Next Steps

Updated after exposing the suitability score column in the JoineryRulesDialog table.

## Just Completed
- JoineryRulesDialog table now includes a "Score" column that shows the same ranking score used by JoineryRules.suggest (n_fasteners * 100 + strength_rating when an edge length is known; otherwise just strength). Shows 0 when the rule cannot place any fastener.
- Dialog tests verify the column is present and that scores incorporate the fastener count when an edge length is set. Tests skip cleanly when Qt/EGL is unavailable.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: additional ranking details or tooltips on the Score / # Fit columns if useful.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
