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
- **Cylindrical + planar mate types** (Onshape-style DOF patterns):
  - Schema: types added; `value` now number | array | null.
  - Cylindrical: 2 DOF – translation + rotation about mate-frame axis (`[trans, rot]`).
  - Planar: 3 DOF – Tx + Ty + rotation about normal (`[tx, ty, rz]`).
  - Solver composes motion in the offset frame; null value projects free components from current pose.
  - Defaults: axis=z (normal) for both.
  - Round-trip, driven, and preserve-projected tests pass (18 assembly tests total).

### Next concrete tasks (Phase 5)
1. CAM toolpaths beyond rectangular strategies (profile from sketch geometry, lead-in arcs).
2. Optional: QR / null-space residual pruning for still-better redundant isolation on the sketch solver.
3. Optional: richer flat-pattern representation (true arc sampling for bend zones, multi-flange with reliefs).
4. Optional: further linear dimension line alignment / tangent-at-end residual polish.
5. Optional: pin-slot mate or full motion limits UI exposure.

## Recently Completed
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
