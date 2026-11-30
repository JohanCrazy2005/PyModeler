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
- **Full morphing spiral toolpath strategy** (Fusion-style Morphed Spiral / linear-morph Archimedean):
  - Implemented `_emit_morph` in ToolpathJob: continuous spiral where radius at each θ is scale(θ) × ray-distance to the tool-center rectangle boundary.
  - Scale decreases linearly with θ; radial pitch controlled by stepover_fraction.
  - Short G01 segments, one plunge per Z-level, covers full rectangle including corners (unlike pure inscribed Archimedean).
  - Radial lead-in/out supported; falls back cleanly for tiny pockets.
  - Schema already accepted "morph"; tests pass (21 toolpath tests).

### Next concrete tasks (Phase 5)
1. Optional: richer flat-pattern representation (true arc sampling for bend zones, multi-flange with reliefs).
2. Optional: QR / null-space residual pruning for still-better redundant isolation on the sketch solver.
3. Optional: further linear dimension line alignment / tangent-at-end residual polish.
4. Optional: pin-slot mate or full motion limits UI exposure.
5. Optional: arc segments in sketch-driven profile toolpaths.

## Recently Completed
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
