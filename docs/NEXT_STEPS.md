# Next Steps

Last updated after fleshing out stock-driven toolpath helpers and rest-machining residuals.

## Just Completed
- Richer `create_toolpath_from_part`: bbox from feature history / sketches, material width/length/thickness (dict or MaterialStore lookup), stock_margin, tool_diameter kwargs. Sets stock_driven metadata. Raises on empty parts.
- Facing strategy overshoots by full tool diameter (negative X when origin=0) so edges are fully cleared.
- Adaptive stepover produces denser outer passes and longer estimated_length.
- Rest-machining: `compute_rest_residuals`, `create_rough_finish_pair`, `compute_residual_mesh` (four corner prisms). `generate()` emits residual corner squares (or "No residual") when rest_machining is on.
- ToolpathJob now validates in `__init__` so out-of-range adaptive factors raise immediately.
- All stock, adaptive, rest, and core toolpath tests green. Main remains runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further joinery polish (bulk import, rule templates, etc.).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: richer multi-pass / multi-depth strategies and true adaptive clearing paths.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
