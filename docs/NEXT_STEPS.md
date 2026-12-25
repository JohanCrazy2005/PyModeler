# Immediate Next Steps

Updated after adding explanatory tooltips to the JoineryRulesDialog Score and # Fit columns.

## Just Completed
- JoineryRulesDialog # Fit and Score columns now have header tooltips explaining their meaning.
- Individual table cells show detailed tooltips: for # Fit the fastener count + spacing/edge_distance used; for Score the exact formula (n × 100 + strength) or why it is zero/strength-only.
- Tests verify both header and cell tooltips are present and informative. Tests skip cleanly when Qt/EGL is unavailable.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: more path-point / guide-rail UI for Sweep and Loft when needed.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
