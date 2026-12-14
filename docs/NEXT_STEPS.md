# Next Steps

Last updated after improving File > Export STEP… to prefer the current Part body, report counts, and note display units.

## Just Completed
- File > Export STEP… now prefers:
  1. Current Part’s recomputed body (if present)
  2. Viewport active mesh
  3. 50 mm sample cube
- Confirmation dialog reports source label, vertex count, face count, and the user’s display-unit preference (while file units remain millimeters).
- Added pure helper `choose_mesh_for_step_export` + unit tests.
- Main branch remains runnable; no schema changes.
- Existing STEP writer tests still pass.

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
