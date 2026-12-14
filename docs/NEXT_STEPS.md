# Next Steps

Last updated after exposing plunge feed rate in toolpath preview with display-unit conversion.

## Just Completed
- ToolpathPreviewDialog now includes a Plunge feed spinbox:
  - Respects display unit preference (mm/min or in/min, suffix, decimals)
  - Converts on the fly (internal ToolpathJob.plunge_feed always remains mm/min)
  - Tooltip explains the conversion
- Simple parse_gcode_paths helper added to core.toolpath for 2D preview segments
- Main branch remains runnable; no schema changes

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
