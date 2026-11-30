# Next Steps (Living Document)

This file is updated by every automation run.

## Critical Process (every run)
1. Read GOAL.md, CHECKLIST.md, PLAN.md, and this file.
2. **Research first** when entering a new area: look on the web at how Fusion 360, Onshape, and Mozaik implement the relevant features. Document findings in `docs/research/`.
3. Only after research: plan the concrete next implementation steps.
4. Implement small, tested increments. Update schemas, tests, and living docs. Push.

## Immediate Priority

**Phase 5 foundations continuing.**

### Done this run
- **Added "coincident" assembly mate type**:
  - Schema enum extended; Mate accepts the type.
  - `solve_mates` aligns the free instance's location (origin) to the grounded instance's location plus optional offset location; rotation of the free instance is left unchanged.
  - Existing rigid/fastened matrix path and revolute/slider stubs unchanged.
  - New test `test_coincident_mate_aligns_origins` covers the behavior; all assembly tests pass (helper fixed to use feature dict instead of missing `add_extrude`).
- Application remains runnable; data validates against updated schema.

### Next concrete tasks (Phase 5)
1. Optional: QR / null-space residual pruning for still-better redundant isolation.
2. Optional: richer flat-pattern representation improvements (true arc sampling for bend zones, or multi-flange with reliefs).
3. Optional: further linear dimension line alignment to actual measured segment direction.
4. Optional: finish / test the tangent-at-end residual more thoroughly.
5. Add more assembly mate types (e.g. parallel, perpendicular, distance) or CAM toolpath improvements.
6. Improve revolute/slider to actually free the expected DOF (rotation about axis / translation along axis).

## Recently Completed
- Coincident assembly mate (origin alignment)
- Improved redundant constraint isolation (contribution-score weighted sequential rank pruning) + full solver restore
- Arc endpoint coincidence residuals (point ↔ arc end)
- Arc start/end angles as free variables + sweep dimension
- Jacobian-rank based under/over/fully constrained detection
- Internal tangent option for circle–circle constraints
- Concentric constraint residual (circle/arc centers coincide)
- Tangent constraint residual (line–circle + external circle–circle)
- Constraint solver midpoint + collinear + residual reporting
- Sheet-metal minimal flat-length helper + bend deduction / polyline helpers
- Pure-Python faceted STEP export stub

## Process reminder
Research first for new areas → small tested increments → update schemas/tests/docs → push. Never break main.
