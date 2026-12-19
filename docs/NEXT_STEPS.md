# Next Steps

Last updated after implementing the missing Mesh AABB helpers (get_aabb, get_aabb_size, get_thickness_estimate) so the previously added Part wrappers and tests actually work.

## Just Completed
- Implemented Mesh.get_aabb() (returns (mins, maxs)), get_aabb_size(), and get_thickness_estimate(axis="auto"|x|y|z).
- Confirmed Part.get_body_aabb() / get_body_thickness_estimate() now function correctly against a body mesh.
- Existing tests/test_mesh_aabb.py (cube, thin plate, Part helpers) now pass.

## Immediate Next Priorities
1. Use the body AABB helpers in joinery auto-thickness, CAM stock sizing, and shop-drawing extent calculations wherever sketch extents are still used as fallback.
2. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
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
