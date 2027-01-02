# Immediate Next Steps

Updated after tool-table G41/G42 wear / D-register compensation.

## Just Completed
- Added schema-validated `ToolEntry` / `ToolTable` (diameter, radius, wear, length_offset).
- `ToolpathJob` now supports `wear_offset`, `comp_register`, `emit_tool_table_g10`, and optional `tool_table` for radius/wear lookup when emitting G41/G42.
- Compensation comments include nominal R, wear, and Reff; optional Fanuc-style `G10 L1 P.. R..` setup line.
- MultiSetupProgram accepts `(job, offset, label)` triples, emits M06 on tool change, and serializes `work_offset` / `comment` per schema.
- `create_rough_finish_pair` assigns distinct tool numbers (rough=1, finish=2 by default).
- New tests in `tests/test_tool_table_compensation.py` (13 cases); cam polish / gcode tests green.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Further CAM polish: helical entry variants, more Multi-Setup settings (lead lengths), controller-specific posts.
4. Optional: exercise `pip install manifold3d` (project.optional-dependencies.boolean) in CI so Boolean-union residual path is covered.

## After that
- Analytic STEP surfaces (deferred until geometry kernel).
- Restore fuller MainWindow feature tree, outliner, and property panel (currently minimal runnable shell).
- Tool-length (H) offset emission and richer tool library UI wiring.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Non-rect residual is a pure-Python centroid-scale approximation (no Boolean required).
- Stock residual uses Boolean cut when engine present, else AABB volume difference.
- Multi-body residual prefers true Boolean union when trueform or manifold3d is installed.
- Application remains runnable: `python -m pymodeler`.
