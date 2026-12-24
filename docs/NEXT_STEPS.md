# Immediate Next Steps

Updated after wiring the compiled edge shader into the QOpenGLWidget paint path (edge vertex data prepared by paintGL; QOpenGLWidget preferred as base class when available).

## Just Completed
- ViewportWidget now prefers QOpenGLWidget as its base when PyQt6 is present.
- Added _collect_edge_positions / get_edge_draw_data: unique edges from scene + residual overlays, with highlight counts matching selection logic.
- paintGL always prepares the edge draw data (stored as last_paint_prepared) and uses it when the shader is compiled and highlight_edges is on.
- get_edge_highlight_shader_status reports uses_qopenglwidget and last_paint_prepared.
- Tests in test_viewport_edge_shader.py cover preparation and selection-driven highlight counts.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: deeper Boolean residual UI refinements.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Bind the prepared edge buffer and actually issue glDrawArrays when a persistent QOpenGLWidget context is current (currently data is prepared; draw is documented).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.
- Deeper joinery integration (auto-suggest material from selected faces / edge attributes).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
