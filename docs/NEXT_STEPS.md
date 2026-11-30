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
- **Real revolute / slider mate DOF handling** (were stubs; coincident mate retained):
  - Schema: optional `axis` (x/y/z) and `value` (radians or distance; null = preserve projected free DOF).
  - Revolute: locks origin + two rotations; free rotation about mate-frame axis.
  - Slider: locks orientation + lateral translation; free translation along mate-frame axis.
  - Solver uses 4x4 composition: `world_free = world_grounded @ offset @ motion` (or inverse).
  - When `value` is null, free component is projected from the current free-instance pose.
  - Defaults: revolute axis=z, slider axis=x.
  - Coincident mate retained (origin alignment).
  - Round-trip, driven, preserve-projected, and coincident tests all pass (14 assembly tests).

### Next concrete tasks (Phase 5)
1. Optional: QR / null-space residual pruning for still-better redundant isolation on the sketch solver.
2. Optional: richer flat-pattern representation (true arc sampling for bend zones, multi-flange with reliefs).
3. Optional: cylindrical / planar mate types (additional DOF patterns).
4. CAM toolpaths beyond current rectangular strategies (profile from sketch geometry, lead-in arcs).
5. Optional: further linear dimension line alignment / tangent-at-end residual polish.

## Recently Completed
- Revolute + slider mate real DOF (axis + value + projection)
- Coincident assembly mate (origin alignment)
- Improved redundant constraint isolation (contribution-score weighted sequential rank pruning) + full solver restore
- Arc endpoint coincidence residuals (point \u2194 arc end)
- Arc start/end angles as free variables + sweep dimension
- Jacobian-rank based under/over/fully constrained detection
- Internal tangent option for circle\u2013circle constraints
- Concentric constraint residual (circle/arc centers coincide)
- Tangent constraint residual (line\u2013circle + external circle\u2013circle)
- Constraint solver midpoint + collinear + residual reporting
- Sheet-metal minimal flat-length helper + bend deduction / polyline helpers
- Pure-Python faceted STEP export stub

## Process reminder
Research first for new areas \u2192 small tested increments \u2192 update schemas/tests/docs \u2192 push. Never break main.
