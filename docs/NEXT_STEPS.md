# Immediate Next Steps

Updated after extending the constraint solver with tangent (line-circle), equal_distance, and angle dimensions.

## Highest priority (Phase 1)
1. Extend constraint solver with remaining schema constraints:
   - tangent (circle–circle external/internal)
   - symmetric, offset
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
- Tests in `tests/test_constraint_solver.py` cover the core cases including new tangent/equal_distance/angle.
- Keep all data validated against JSON schemas in `schemas/`.
- Pure Python + scipy/numpy only.
