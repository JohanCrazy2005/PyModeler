# Next Steps

Last updated after restoring full Sketch model and adding symmetric constraint.

## Just Completed
- Restored complete `sketch.py` (entities, constraints, dimensions, validation, create_rectangle_sketch, extract_simple_profiles with line loops + arc splicing, hole nesting).
- Added `symmetric` constraint type to the sketch schema, Sketch convenience method (`add_symmetric`), and residual computation in the Gauss-Newton solver (midpoint on axis + connecting vector perpendicular to axis).
- New test `test_symmetric_points_about_axis` verifies mirror behavior.
- Basic sketch tests and constraint solver tests (including equal_radius) all pass.
- Profile extraction tests (rectangle, nested holes, arc-joined loop) pass.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (preview mesh done; next: optional CadQuery preview solid export or UI mesh viewport).
7. Optional: Performance / large assembly handling.
8. Optional: continue expanding the full constraint solver (better redundancy reporting, UI visual feedback, additional geometric types).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
