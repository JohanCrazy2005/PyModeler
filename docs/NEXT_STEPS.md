# Next Steps

Last updated after wiring File > Export STEP… to the faceted writer (active mesh or sample cube).

## Just Completed
- File menu now has “Export STEP…” that:
  - Asks for a save path (*.stp / *.step)
  - Uses the viewport’s active mesh when available, otherwise a 50 mm sample cube
  - Calls the existing pure-Python faceted exporter (SI_UNIT millimeters + geometric context)
  - Shows a confirmation dialog noting the stub nature and units
- Main branch remains runnable; no schema changes.
- Existing STEP tests still cover the writer.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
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
