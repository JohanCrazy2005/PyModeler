# PyModeler Plan (Living)

High-level roadmap. Detailed task queue lives in NEXT_STEPS.md; completion tracking in CHECKLIST.md.

## Current status (2026-11-29)
- Phases 0–4 complete (sketching, parametric features, parts/assemblies, manufacturing helpers, viewport, advanced features, canvas/dimension polish, basic STEP stub).
- Phase 5 in progress:
  - Lightweight constraint solver: full residual set (horizontal/vertical/coincident incl. arc ends, parallel, perpendicular, equal, tangent line-circle + circle-circle internal/external, concentric, midpoint, collinear, fixed), free arc angles + radii, Jacobian-rank DOF status, contribution-score weighted sequential rank-based redundant isolation, residual reporting.
  - Assemblies: rigid/fastened (matrix), revolute/slider stubs, coincident (origin alignment).
  - Sheet-metal: rule store, bend allowance, minimal flat-length helper.
  - Pure-Python faceted STEP export stub.

## Near-term Phase 5 priorities
1. Optional QR/null-space redundant isolation.
2. Richer sheet-metal flat pattern (true arcs / multi-flange).
3. CAM toolpaths beyond stubs; more assembly mate types (parallel, distance, true revolute DOF).

## Architecture constraints (unchanged)
- PyQt6 UI, JSON Schema validation for all major data modules, cross-platform public Python libraries only.
- Small, tested, complete increments; main branch always runnable.
