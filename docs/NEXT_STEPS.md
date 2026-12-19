# Next Steps

Last updated after adding Mesh/Part AABB helpers (get_aabb, get_aabb_size, get_thickness_estimate) so body extents can replace sketch-extent fallbacks.

## Just Completed
- Added Mesh.get_aabb(), get_aabb_size(), and get_thickness_estimate() (smallest AABB dimension or named axis).
- Added Part.get_body_aabb() and get_body_thickness_estimate() convenience methods.
- New unit tests in tests/test_mesh_aabb.py covering cubes, thin plates, and Part helpers.
- All related core tests remain green.

## Immediate Next Priorities
1. Optional: use the new body AABB helpers in joinery auto-thickness, CAM stock, and shop-drawing extent calculations where sketch extents are still used.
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
