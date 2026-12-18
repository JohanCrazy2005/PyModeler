# Next Steps

Last updated after adding equal_radius geometric constraint support.

## Just Completed
- Restored full sketch.py (including extract_simple_profiles and helpers) that had been accidentally truncated.
- Added `equal_radius` constraint type to the sketch schema, Sketch convenience method (`add_equal_radius`), and residual computation in the Gauss-Newton solver.
- New test `test_equal_radius` verifies two circles are driven to identical radii.
- Constraint solver tests (14) all pass.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (preview mesh done; next: optional CadQuery preview solid export or UI mesh viewport).
7. Optional: Performance / large assembly handling.
8. Optional: continue expanding the full constraint solver (symmetric, better redundancy reporting, UI visual feedback).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
