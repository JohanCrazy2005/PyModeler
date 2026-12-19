# Next Steps

Last updated after adding equal_distance constraint residual (schema + solver + convenience method + test).

## Just Completed
- Added equal_distance geometric constraint (dist(A,B) == dist(C,D)) residual in constraint_solver.py.
- Added schema enum entry, Sketch.add_equal_distance convenience, and unit test.
- Constraint solver tests pass.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
4. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
5. Optional: Full B-Rep sheet-metal unfold polish (multi-body shaped previews now in UI; next: optional CadQuery preview solid export or branched multi-body meshes).
6. Optional: Performance / large assembly handling.
7. Optional: continue expanding the full constraint solver (better redundancy reporting, UI visual feedback for equal_distance / symmetric and other types, additional geometric types such as offset).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
