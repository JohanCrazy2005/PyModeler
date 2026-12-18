# Next Steps

Last updated after adding Sketch constraint convenience methods (add_horizontal, add_coincident, add_constraint, get_entity, etc.).

## Just Completed
- Added missing convenience methods on `Sketch` (`add_constraint`, `add_horizontal`, `add_vertical`, `add_coincident`, `add_parallel`, `add_perpendicular`, `add_equal`, `add_tangent`, `add_midpoint`, `add_concentric`, `add_collinear`, `add_fixed`, and `get_entity`).
- These make the geometric constraint solver fully usable from tests and UI code without manual dict construction.
- Constraint solver tests (and related sketch / parametric tests) now pass cleanly.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (preview mesh done; next: optional CadQuery preview solid export or UI mesh viewport).
7. Optional: Performance / large assembly handling.
8. Optional: continue expanding the full constraint solver (symmetric, equal-radius, better redundancy reporting, UI visual feedback).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
