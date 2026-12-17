# Next Steps

Last updated after polishing rest machining residual inset for finish toolpaths.

## Just Completed
- When `ToolpathJob.rest_machining=True` and `previous_tool_diameter > tool_diameter`, the finish path inset is increased by the approximate residual radial stock `(prev - current)/2`.
- A G-code comment documents the residual and previous tool; estimated length is slightly adjusted.
- New test `test_rest_machining_residual_inset_and_comment` covers the behavior. Research note in `docs/research/cam-polish.md` updated.
- CHECKLIST Phase 4 rest-machining item marked complete (simple geometric approximation).

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials).
7. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
