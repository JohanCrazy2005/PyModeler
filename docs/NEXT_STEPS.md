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
- Made **arc start_angle and end_angle free variables** in the constraint solver:
  - Included in the variable vector alongside free points and radii.
  - Written back to the arc entities after solve.
  - Driving dimension of type "angle" targeting a single arc entity drives the absolute sweep (end − start).
  - Jacobian-rank analysis automatically accounts for the new variables.
  - New test `test_arc_sweep_angle_dimension` verifies sweep adjustment and under-constrained residual DOF.
  - Research note updated.

### Next concrete tasks (Phase 5)
1. Optional: further linear dimension line alignment to actual measured segment direction.
2. Optional: richer flat-pattern representation improvements (true arc sampling for bend zones, or multi-flange with reliefs).
3. Optional: start isolating which constraints are redundant (QR / null-space based).
4. Optional: arc endpoint coincidence / tangent-at-end residuals so free angles participate in point constraints.

## Recently Completed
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
