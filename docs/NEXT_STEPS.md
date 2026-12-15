# Next Steps

Last updated after restoring full ToolpathJob + origin_x/origin_y after accidental wipe.

## Just Completed
- Restored full `src/pymodeler/core/toolpath.py` (was reduced to a non-functional stub).
- Restored full `src/pymodeler/ui/toolpath_preview.py` (was emptied).
- ToolpathJob origin_x / origin_y (default 0) applied to all XY coordinates in G-code.
- ToolpathPreviewDialog Origin X / Y spinboxes (display-unit aware).
- Coolant / coolant_dwell / multi-setup / core toolpath tests green again.
- Main branch remains runnable.

## Immediate Next Priorities
1. Flesh out stock-driven helpers so remaining CAM tests pass: richer `create_toolpath_from_part` (bbox from feature history, material width/length/thickness, margin, tool_diameter kwargs), facing overshoot, adaptive stepover emission, rest-machining residual paths, `create_rough_finish_pair` kwargs.
2. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (remaining labels, status bar if more rates exposed).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
