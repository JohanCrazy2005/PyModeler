# Next Steps

Last updated after implementing equal_distance residual in the constraint solver.

## Just Completed
- Implemented equal_distance residual (dist(A,B) == dist(C,D)) in constraint_solver.py.
- Confirmed existing schema enum, Sketch.add_equal_distance, and unit test now pass.
- All constraint solver tests pass.

## Immediate Next Priorities
1. Optional: continue expanding the full constraint solver (additional geometric types such as offset, better redundancy reporting, UI visual feedback for equal_distance / symmetric and other types).
2. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (multi-body shaped previews now in UI; next: optional CadQuery preview solid export or branched multi-body meshes).
7. Optional: Performance / large assembly handling.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
