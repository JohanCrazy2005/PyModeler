# PyModeler Plan (Living)

High-level roadmap. Detailed task queue lives in NEXT_STEPS.md; completion tracking in CHECKLIST.md.

## Current status (2026-11-30)
- Phases 0\u20134 complete (sketching, parametric features, parts/assemblies, manufacturing helpers, viewport, advanced features, canvas/dimension polish, basic STEP stub).
- Phase 5 in progress:
  - Lightweight constraint solver: full residual set, Jacobian-rank DOF status, contribution-score weighted sequential rank-based redundant isolation.
  - Assembly mates: rigid/fastened (full lock), coincident (origin), + revolute/slider with real 1-DOF handling (axis + driven/projected value).
  - Sheet-metal: rule store, bend allowance, minimal flat-length helper.
  - Pure-Python faceted STEP export stub.
  - Rectangular toolpath/G-code generator (pocket/contour, multiple strategies).

## Near-term Phase 5 priorities
1. Optional QR/null-space redundant isolation for sketch solver.
2. Richer sheet-metal flat pattern (true arcs / multi-flange).
3. Additional mate types (cylindrical, planar); CAM toolpaths from sketch geometry.

## Architecture constraints (unchanged)
- PyQt6 UI, JSON Schema validation for all major data modules, cross-platform public Python libraries only.
- Small, tested, complete increments; main branch always runnable.
