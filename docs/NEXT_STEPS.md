# Next Steps

Last updated after adding multi-body pure-Python shaped flat-preview meshes (stacked independent linear chains) and exposing them via Manufacturing menu.

## Just Completed
- Added `make_multi_body_shaped_flat_preview_meshes` in sheet_metal_brep.py: generates one schema-validated shaped path-following Mesh per body, offset in Y by width+margin.
- Updated get_brep_status capabilities list.
- Added Manufacturing → "Add Multi-Body Shaped Flat Previews to Viewport" action that places two sample bodies (L-bracket + channel) into the scene.
- New unit tests covering mesh validation, Y offsets, and status capability.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (multi-body shaped previews now in UI; next: optional CadQuery preview solid export or branched multi-body meshes).
7. Optional: Performance / large assembly handling.
8. Optional: continue expanding the full constraint solver (better redundancy reporting, UI visual feedback, additional geometric types).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
