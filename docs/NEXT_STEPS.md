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
- **Completed and improved the constraint solver** (main was truncated after helpers only; `solve_sketch` was missing):
  - Full residual implementation for horizontal, vertical, coincident (point-point + point-arc-end + arc-end-arc-end), parallel, perpendicular, equal, tangent (line-circle + circle-circle external/internal), concentric, midpoint, collinear, fixed.
  - Free variables: point coordinates (non-fixed), circle/arc radii, arc start/end angles.
  - Driving dimensions (length, distance, radius, diameter, angle, ordinate, optional sweep).
  - Gauss-Newton iteration with numerical Jacobian (numpy only), residual norm reporting.
  - Jacobian-rank DOF status (under/fully/over/failed).
  - **Improved redundant isolation**: sequential rank pruning weighted by residual-contribution scores (prefer dropping low-contribution candidates).
  - Tests cover rectangle constraints, coincident points, arc-endpoint coincidence (with radius drive), line-circle tangent, concentric, and rank/redundant reporting. All pass.
- Application remains runnable; solver is schema-compatible.

### Next concrete tasks (Phase 5)
1. Optional: QR / null-space residual pruning for still-better redundant isolation.
2. Optional: richer flat-pattern representation improvements (true arc sampling for bend zones, or multi-flange with reliefs).
3. Optional: further linear dimension line alignment to actual measured segment direction.
4. Optional: finish / test the tangent-at-end residual more thoroughly.
5. Add more assembly mate types or CAM toolpath improvements when solver is stable.

## Recently Completed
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
