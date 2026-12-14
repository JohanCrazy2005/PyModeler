# Next Steps

Last updated after exposing spindle speed and safe-Z in toolpath preview (safe-Z with display-unit conversion).

## Just Completed
- ToolpathPreviewDialog now includes Spindle speed (RPM) and Safe Z controls:
  - Spindle is integer RPM, emitted as Sxxxx + M03 in G-code
  - Safe Z respects display unit preference (mm/in, suffix, decimals)
  - Internal storage remains mm for lengths and integer for spindle
- Plunge feed spinbox remains (display-unit aware)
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
