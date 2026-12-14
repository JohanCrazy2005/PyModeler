# Next Steps

Last updated after implementing choose_mesh_for_step_export + wiring File > Export STEP… to prefer Part body, report counts, and note display units.

## Just Completed
- Added pure helper `choose_mesh_for_step_export(part, viewport_mesh, sample_size)` with preference order:
  1. Current Part’s recomputed body (if present and non-empty)
  2. Viewport active mesh
  3. 50 mm sample cube
- File > Export STEP… uses the helper; confirmation dialog reports source label, vertex count, face count, and the user’s display-unit preference (file units remain millimeters).
- Unit tests cover all three preference paths.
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
