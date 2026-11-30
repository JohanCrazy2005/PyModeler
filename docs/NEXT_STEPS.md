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
- **QR / null-space residual pruning** for better redundant isolation on the sketch solver (actual implementation restored and applied):
  - Replaced sequential rank-drop with a greedy maximal independent-set selection on residual rows.
  - Prefers high residual-contribution residuals (QR/null-space style rank-revealing selection).
  - Stable SVD rank retained; low-contribution dependent residuals reported as prune candidates.
  - Existing tests strengthened (duplicate horizontals); all constraint-solver tests pass.
- Restored previously broken `toolpath.py` and `viewport.py` from git history so the main branch remains importable/runnable.

### Next concrete tasks (Phase 5)
1. Optional: further linear dimension line alignment / tangent-at-end residual polish.
2. Optional: pin-slot mate or full motion limits UI exposure.
3. Optional: arc segments in sketch-driven profile toolpaths.
4. Optional: multi-flange with proper corner relief geometry (beyond simple notches).
5. Optional: expose null-space basis or free-variable indicators from the solver.

## Recently Completed
- QR / null-space residual pruning (greedy independent-set) for sketch solver
- Richer flat-pattern representation (true arc sampling for bend zones + optional relief notches)
- Full morphing spiral toolpath strategy
- Sketch-driven profile toolpaths with tangent lead-in arcs
- Cylindrical + planar mates (2-DOF / 3-DOF with projection)
- Revolute + slider mate real DOF (axis + value + projection)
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
