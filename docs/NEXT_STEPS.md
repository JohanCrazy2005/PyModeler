# Next Steps

Last updated after implementing the missing residual for the symmetric geometric constraint in the solver (convenience method and schema already existed).

## Just Completed
- Added symmetric constraint residual (midpoint-on-axis + A-B perpendicular to axis direction) in constraint_solver.py.
- Added unit test covering reflection across a vertical axis.
- Tests for the constraint solver pass.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
4. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
5. Optional: Full B-Rep sheet-metal unfold polish (multi-body shaped previews now in UI; next: optional CadQuery preview solid export or branched multi-body meshes).
6. Optional: Performance / large assembly handling.
7. Optional: continue expanding the full constraint solver (better redundancy reporting, UI visual feedback for symmetric and other types, additional geometric types such as equal-distance or offset).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
