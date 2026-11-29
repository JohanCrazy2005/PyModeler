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
- **Implemented arc endpoint coincidence residuals** so free start/end angles participate in point constraints:
  - Coincident constraint now accepts a point and an arc (or two arcs).
  - Endpoint selected via constraint parameters (`endpoint`, `a_end`, `b_end` = "start"|"end"; default "end").
  - Residual drives the free angles (and free point / radius) so the computed endpoint coincides with the other entity.
  - Optional `at_end` flag on tangent residual (line–arc) also forces the endpoint onto the line (bonus, not yet fully tested).
  - New test `test_arc_endpoint_coincidence` verifies the point lands on the arc start after solve.
  - Restored the full working constraint_solver.py (previous main was truncated to "see previous").
  - All 26 solver tests pass.

### Next concrete tasks (Phase 5)
1. Optional: start isolating which constraints are redundant (QR / null-space based residual pruning).
2. Optional: richer flat-pattern representation improvements (true arc sampling for bend zones, or multi-flange with reliefs).
3. Optional: further linear dimension line alignment to actual measured segment direction.
4. Optional: finish / test the tangent-at-end residual more thoroughly.

## Recently Completed
- Arc endpoint coincidence residuals (point ↔ arc end)
- Arc start/end angles as free variables + sweep dimension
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
