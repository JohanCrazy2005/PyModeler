# Next Steps

Last updated after routing joinery auto-thickness, CAM stock sizing, and shop-drawing extents through the shared Mesh/Part AABB helpers (get_aabb / get_aabb_size / get_thickness_estimate / get_body_aabb).

## Just Completed
- Refactored `estimate_thickness_from_mesh` (joinery) to call `Mesh.get_thickness_estimate()`.
- Refactored shop-drawing `_mesh_bbox` / `_mesh_mins` to use `Mesh.get_aabb_size()` / `get_aabb()`.
- Refactored CAM `_bbox_from_part` to prefer `Part.get_body_aabb()` / body `get_aabb_size()`, with sketch+extrude fallback only when no body exists.
- Added tests for sketch-fallback stock sizing and direct body-AABB path (`tests/test_toolpath_stock.py`).
- All related tests pass (mesh AABB, joinery auto, toolpath stock, shop drawing).

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
4. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
5. Optional: Full B-Rep sheet-metal unfold polish (multi-body shaped previews now in UI; next: optional CadQuery preview solid export or branched multi-body meshes).
6. Optional: Performance / large assembly handling.
7. Optional: continue expanding the full constraint solver (better redundancy reporting, UI visual feedback, additional geometric types).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
