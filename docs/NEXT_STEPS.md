# Immediate Next Steps

Updated after adding Jacobian-rank based DOF analysis and per-constraint residual reporting to the constraint solver.

## Highest priority (Phase 1)
1. Wire solver into the sketch editor UI so constraints update live (or on “Solve” button) and show status badges (under/fully/over from constraint_status).
2. Improve profile extraction for extrude/revolve so solved sketches produce clean closed profiles.
3. Use the new per_constraint_residuals and constraint_status for visual feedback in the sketch canvas.

## After that
- Viewport face/edge picking for feature selection.
- Stronger assembly mates.
- Manufacturing drawing polish.

## Notes
- Solver lives in `src/pymodeler/core/constraint_solver.py` and attaches `Sketch.solve()`.
- `solve()` now returns `dof_from_rank`, `rank`, `redundant_count`, `constraint_status` ("under"/"fully"/"over"), and `per_constraint_residuals`.
- Tests in `tests/test_constraint_solver.py` cover the core cases plus new DOF analysis tests.
- Keep all data validated against JSON schemas in `schemas/`.
- Pure Python + scipy/numpy only.
