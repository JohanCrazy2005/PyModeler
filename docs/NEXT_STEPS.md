# Immediate Next Steps

Updated after implementing a real Jacobian-rank DOF constraint solver and wiring a Solve button + status badge into the sketch editor UI.

## Highest priority (Phase 1)
1. Live / incremental solving while dragging entities on the canvas (currently Solve is explicit).
2. Improve profile extraction for extrude/revolve so solved sketches produce clean closed profiles (circles, arcs, more robust loops).
3. Color individual entities by their local DOF status (not just global sketch status) using per_constraint_residuals.

## After that
- Viewport face/edge picking for feature selection.
- Stronger assembly mates.
- Manufacturing drawing polish.

## Notes
- Solver lives in `src/pymodeler/core/constraint_solver.py` and attaches `Sketch.solve()`.
- `solve()` returns `dof_from_rank`, `rank`, `redundant_count`, `constraint_status` ("under"/"fully"/"over"), and `per_constraint_residuals`.
- Status is stored on `sketch.metadata` for canvas coloring.
- Sketch editor has a "Solve" button and colored status label.
- Tests in `tests/test_constraint_solver.py` cover the core cases plus DOF analysis.
- Keep all data validated against JSON schemas in `schemas/`.
- Pure Python + scipy/numpy only.
