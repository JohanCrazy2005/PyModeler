# Immediate Next Steps

Updated after adding persistent edge VAO across frames and proper MVP / edge_color uniform upload on the edge-highlight shader path.

## Just Completed
- ViewportWidget now keeps a persistent VBO/VAO for edge drawing (created once, buffer re-uploaded only when vertex data changes).
- set_mvp_matrix() and set_edge_color() store values that are uploaded as 'mvp' and 'edge_color' uniforms when a GL context is current.
- Status reports mvp_set, vao_persistent, edge_color, and per-draw mvp_uploaded / color_uploaded / vao_persistent flags.
- Headless path remains fully safe; new tests cover storage and non-crashing paint path.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: deeper Boolean residual UI refinements.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further GL polish (geometry-shader constant-width lines, multi-pass edge colors for selection vs base).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.
- Deeper joinery integration (auto-suggest material from selected faces / edge attributes).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
