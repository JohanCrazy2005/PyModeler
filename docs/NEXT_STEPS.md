# Next Steps

Last updated after finishing the wiring of Mesh/Part AABB helpers into shop-drawing extents and cut-list bounding boxes (CAM stock sizing and joinery auto-thickness were already routed).

## Just Completed
- Updated shop-drawing `_mesh_bbox` / `_mesh_mins` to prefer `Mesh.get_aabb_size()` / `get_aabb()`.
- Updated cut-list `_bounding_box_size` to prefer the same helpers.
- CAM `_bbox_from_part` and joinery thickness estimation already use the helpers (from prior commits).
- Related tests continue to pass.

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
