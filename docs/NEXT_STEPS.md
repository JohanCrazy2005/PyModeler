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
- **Tangent lead-out arcs for sketch-driven profile toolpaths**:
  - Added optional `lead_out_radius` / `lead_out_sweep` to `generate_sketch_profile_gcode`.
  - Computes a circular arc that departs the profile end with matching tangent.
  - Research note in docs/research/tangent-lead-out.md.
  - Test verifying G03 lead-out presence; all profile tests pass.

### Done previous run
- **Tangent lead-in arcs for sketch-driven profile toolpaths**:
  - Added optional `lead_in_radius` / `lead_in_sweep` to `generate_sketch_profile_gcode`.
  - Computes a circular arc that approaches the profile start with matching tangent.
  - Research note in docs/research/tangent-lead-in.md.
  - Test verifying G03 lead-in presence; all profile tests pass.

### Next concrete tasks (Phase 5)
2. Optional: further linear dimension line alignment / tangent-at-end residual polish.
3. Optional: pin-slot mate or full motion limits UI exposure.
4. Optional: multi-flange with proper corner relief geometry (beyond simple notches).
5. Optional: expose null-space basis or free-variable indicators from the solver.
6. Optional: IJK arc format in addition to R-format for better robustness.
7. Optional: separate lead-in/out side selection or linear lead segments for compensation.

## Recently Completed
- Tangent lead-out arcs for profile toolpaths
- Tangent lead-in arcs for profile toolpaths
- Proper parallel offset for mixed line/arc profiles
- Arc segments in sketch-driven profile toolpaths (G02/G03)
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
