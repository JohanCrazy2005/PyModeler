# Next Steps

Last updated after exposing tool number in toolpath preview and G-code (Txx).

## Just Completed
- ToolpathPreviewDialog now includes a Tool number (T1–T99) spinbox.
- ToolpathJob stores tool_number (default 1), includes it in to_dict / from_dict / schema validation, and emits Txx in generated G-code.
- Added helix_radius / helix_pitch properties as aliases for internal helical_* attributes so UI and tests stay consistent.
- Main branch remains runnable; no schema changes required (tool_number already present).

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (remaining labels, status bar if more rates exposed).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
