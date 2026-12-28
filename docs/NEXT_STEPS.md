# Immediate Next Steps

Updated after adding optional geometry-shader constant-width line support in the viewport edge path (`src/pymodeler/render/viewport.py`). Falls back to glLineWidth when the geometry shader is unavailable. Tests cover source presence and headless initialization.

## Just Completed
- Geometry shader (`_EDGE_GEO_SHADER`) expands GL_LINES to screen-space width quads (triangle strip).
- `initializeGL` attempts to compile both the base and geo programs via moderngl.
- `_issue_edge_draw` prefers the geo program when `screen_space_line_width` is True and compilation succeeded; uploads `u_line_width` / `u_viewport`.
- Status includes `geometry_shader`, `geo_shader_compiled`, `constant_width_lines_available`, and `used_geometry_shader`.
- Unit tests in `tests/test_viewport_edge_shader.py` pass; main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice remains mesh face-clip approximation only).
2. Optional: improved occlusion-aware HLR and assembly views for richer shop drawings.
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent. One pre-existing SweepFeature._generate_stations gap remains.
