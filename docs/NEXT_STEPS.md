# Next Steps

Last updated after restoring corrupted core files (sketch.py, sketch schema, tests, CHECKLIST, PLAN) and confirming equal_distance + offset support.

## Just Completed
- Restored broken main-branch files that had been overwritten with PLACEHOLDER (sketch.py, schemas/sketch.schema.json, tests/test_constraint_solver.py, docs/CHECKLIST.md, docs/PLAN.md).
- Re-added Sketch.add_equal_distance and Sketch.add_offset convenience methods.
- Ensured schema enum includes equal_distance and offset.
- Extended unit tests for both new constraint types.
- All constraint-solver tests expected to pass once the restored package is exercised.

## Immediate Next Priorities
1. Optional: polish redundancy reporting (more informative messages / UI badge for candidate redundant constraints).
2. Optional: UI visual feedback badges for equal_distance, symmetric, and offset constraints in the sketch canvas.
3. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
6. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
7. Optional: Full B-Rep sheet-metal unfold polish (multi-body shaped previews now in UI; next: optional CadQuery preview solid export or branched multi-body meshes).
8. Optional: Performance / large assembly handling.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
