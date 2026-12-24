# Immediate Next Steps

Updated after binding the prepared edge buffer and issuing glDrawArrays from the QOpenGLWidget paint path (when a persistent context is current).

## Just Completed
- ViewportWidget.paintGL now calls _issue_edge_draw after preparing vertex data.
- Prepared buffer is a flat float list of edge endpoints (positions).
- When shader is compiled and a GL context is current, VBO/VAO are created/bound, program used, glLineWidth set, and glDrawArrays(GL_LINES) issued.
- Headless path remains safe (all GL calls guarded); tests cover buffer contents and non-crashing draw attempt.
- get_edge_highlight_shader_status reports last_paint_prepared including draw_attempted / draw_issued.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: deeper Boolean residual UI refinements.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: persistent edge VAO across frames and proper MVP uniform upload for the edge program.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.
- Deeper joinery integration (auto-suggest material from selected faces / edge attributes).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
