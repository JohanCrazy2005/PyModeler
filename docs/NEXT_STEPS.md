# Next Steps

Last updated after adding shaped path-following pure-Python flat-preview mesh (follows unfolded centerline with sampled bend arcs) and exposing it via Manufacturing menu.

## Just Completed
- Added `make_shaped_flat_preview_mesh` in sheet_metal_brep.py: builds a thin constant-thickness strip whose centerline follows the true flat pattern (straight flanges + arc samples). Schema-validated Mesh, always available.
- Fixed degenerate case of rectangular preview to always produce a valid Mesh.
- Updated get_brep_status capabilities list.
- Added Manufacturing → "Add Shaped Flat Preview to Viewport" action that places a sample L-bracket shaped mesh into the scene.
- New unit tests for both rectangular and shaped preview meshes (including degenerate handling and validation).

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (shaped preview mesh now in UI; next: optional CadQuery preview solid export or multi-body shaped meshes).
7. Optional: Performance / large assembly handling.
8. Optional: continue expanding the full constraint solver (better redundancy reporting, UI visual feedback, additional geometric types).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
