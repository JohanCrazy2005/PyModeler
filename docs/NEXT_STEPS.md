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
- Added **concentric** constraint residual to the lightweight solver:
  - Two circles/arcs: centers coincide (`dx == 0`, `dy == 0`).
  - Uses existing `_circle_center_radius` helper.
  - `Sketch.add_concentric(circle_a, circle_b)` convenience API.
  - Tests: `test_concentric_circles`, `test_concentric_circle_arc`.
  - Research note and checklist updated.

### Next concrete tasks (Phase 5)
1. Optional: internal tangent option for circle–circle (via constraint parameters or min residual).
2. Optional: richer flat-pattern representation (simple 2D polyline of flanges + bend zones, or bend deduction from outside dimensions).
3. Optional: further linear dimension line alignment to actual measured segment direction.
4. Optional: start Jacobian-rank based under/over-constrained detection.

## Recently Completed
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
