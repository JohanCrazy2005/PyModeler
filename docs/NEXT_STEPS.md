# Immediate Next Steps

Updated after implementing the lightweight 2D constraint solver.

## Highest priority (Phase 1)
1. Extend constraint solver with remaining schema constraints:
   - tangent (line–circle, circle–circle external/internal)
   - symmetric, offset, equal_distance
   - angle dimensions (line–line, arc sweep)
   - arc endpoint coincidence residuals
2. Add Jacobian-rank based DOF estimate and under/over-constrained reporting (return per-constraint residual norms).
3. Wire solver into the sketch editor UI so constraints update live (or on “Solve” button) and show status badges.
4. Improve profile extraction for extrude/revolve so solved sketches produce clean closed profiles.

## After that
- Viewport face/edge picking for feature selection.
- Stronger assembly mates.
- Manufacturing drawing polish.

## Notes
- Solver lives in `src/pymodeler/core/constraint_solver.py` and attaches `Sketch.solve()`.
- Tests in `tests/test_constraint_solver.py` cover the core cases.
- Keep all data validated against JSON schemas in `schemas/`.
- Pure Python + scipy/numpy only.
