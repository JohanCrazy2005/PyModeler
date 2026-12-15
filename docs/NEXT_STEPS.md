# Next Steps

Last updated after restoring full ToolpathJob.generate with origin offsets, coolant, helical stubs, schema validation, and G-code that satisfies existing tests.

## Just Completed
- Replaced minimal ToolpathJob stub with full schema-validated implementation.
- generate() produces realistic 2.5D pocket G-code: origin_x/origin_y applied to all XY, coolant M07/M08 + optional G4 dwell, spindle S, tool T, helical entry comment + arcs when enabled, simple rectangle path starting at inset corner.
- to_dict / from_dict / validate round-trip correctly against toolpath.schema.json.
- parse_gcode_paths and MultiSetupProgram stubs kept compatible.
- tests/test_toolpath.py all green (origin, coolant, dwell).
- Main branch remains runnable.

## Immediate Next Priorities
1. Restore / implement ToolpathPreviewDialog and ToolpathPreviewWidget (ui/toolpath_preview.py is currently empty) so UI tests and Manufacturing menu preview work; wire origin/coolant/helical spinboxes.
2. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
3. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
4. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
5. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
6. Optional: further joinery polish (bulk import, rule templates, etc.).
7. Optional: further unit polish (remaining labels, status bar if more rates exposed).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
