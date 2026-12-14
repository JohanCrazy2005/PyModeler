# Next Steps

Last updated after improving the faceted STEP writer with a units note and string helper.

## Just Completed
- STEP exporter refactored: shared `_generate_step_lines` used by both file and string paths.
- `export_mesh_to_step_str` now implemented (returns identical content).
- FILE_DESCRIPTION now includes an explicit "Units: millimeters" note (project base unit).
- Tests cover the string helper and the units note; all green.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section views, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (tooltips, remaining labels).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
