# PyModeler Plan (Living)

High-level roadmap. Detailed task queue lives in NEXT_STEPS.md; completion tracking in CHECKLIST.md.

## Current status (2026-11-30 — tangent lead-out arcs)
- Phases 0–4 complete (sketching, parametric features, parts/assemblies, manufacturing helpers, viewport, advanced features, canvas/dimension polish, basic STEP stub).
- Phase 5 in progress:
  - Lightweight constraint solver: full residual set, Jacobian-rank DOF status, QR/null-space style greedy independent-set residual pruning for better redundant isolation (implemented and tested).
  - Assembly mates: rigid/fastened (full lock), coincident (origin), revolute/slider (1-DOF), cylindrical (2-DOF Tz+Rz), planar (3-DOF Tx+Ty+Rz) with driven/projected values.
  - Sheet-metal: rule store, bend allowance, minimal flat-length helper, richer flat-pattern with true neutral-axis arc sampling + optional relief notches.
  - Pure-Python faceted STEP export stub.
  - Rectangular toolpath/G-code generator (pocket/contour, multiple strategies).
  - Sketch-driven profile toolpaths with offset, arc segments, tangent lead-in and lead-out arcs.

## Near-term Phase 5 priorities
1. Proper parallel offset for mixed line/arc profiles — done.
2. Tangent lead-in arcs for profile toolpaths — done.
3. Tangent lead-out arcs for profile toolpaths — done this run.
4. Optional: further linear dimension line alignment / tangent-at-end residual polish.
5. Optional: IJK arc format in addition to R-format for better robustness.

## Architecture constraints (unchanged)
- PyQt6 UI, JSON Schema validation for all major data modules, cross-platform public Python libraries only.
- Small, tested, complete increments; main branch always runnable.
