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
- Added **Jacobian-rank based under/over/fully constrained detection**:
  - Numerical finite-difference Jacobian of the residual function.
  - Rank via `np.linalg.matrix_rank`.
  - `dof_from_rank = n_vars − rank`, `redundant_count = n_eq − rank`.
  - `constraint_status` ∈ {"under", "fully", "over"} reported in `solve_sketch` result.
  - Tests for fully constrained fixed rectangle, under-constrained free point, and redundant horizontal.
  - Research note updated.
  - Also fixed a misplaced concentric test that was nested inside the internal-tangent test.

### Next concrete tasks (Phase 5)
1. Optional: further linear dimension line alignment to actual measured segment direction.
2. Optional: arc start/end angles as free variables in the solver.
3. Optional: richer flat-pattern representation improvements (true arc sampling for bend zones, or multi-flange with reliefs).
4. Optional: start isolating which constraints are redundant (QR / null-space based).

## Recently Completed
- Jacobian-rank based under/over/fully constrained detection
- Internal tangent option for circle–circle constraints
- Concentric constraint residual (circle/arc centers coincide)
- Tangent constraint residual (line–circle + external circle–circle)
- Constraint solver midpoint + collinear + residual reporting
- Sheet-metal minimal flat-length helper + bend deduction / polyline helpers
- Pure-Python faceted STEP export stub
- Better radial leaders for radius/diameter dimensions
- Dimension line between extensions (standard CAD style)
- Dimension leaders with arrowheads + extension lines
- Canvas dimension leader visualization
- Ordinate badge alignment snapping
- Shell openings produce rim walls
- Canvas badge polish (SVG glyphs, drag, in-place edit)

## Process reminder
Research first for new areas → small tested increments → update schemas/tests/docs → push. Never break main.
