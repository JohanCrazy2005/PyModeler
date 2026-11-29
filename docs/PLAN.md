# PyModeler Plan (Living)

High-level roadmap. Detailed task queue lives in NEXT_STEPS.md; completion tracking in CHECKLIST.md.

## Current status (2026-11-29)
- Phases 0–4 complete (sketching, parametric features, parts/assemblies, manufacturing helpers, viewport, advanced features, canvas/dimension polish, basic STEP stub).
- Phase 5 in progress:
  - Lightweight constraint solver: horizontal, vertical, coincident, parallel, perpendicular, equal, fixed, midpoint, collinear, **tangent** (line–circle + external circle–circle), **concentric**, residual reporting, dof_estimate.
  - Sheet-metal: rule store, bend allowance, minimal flat-length helper.
  - Pure-Python faceted STEP export stub.

## Near-term Phase 5 priorities
1. Internal tangent option for circle–circle.
2. Richer sheet-metal flat pattern (polyline / bend deduction).
3. Jacobian-rank under/over constrained detection.
4. CAM toolpaths beyond stubs; more assembly mate types.

## Architecture constraints (unchanged)
- PyQt6 UI, JSON Schema validation for all major data modules, cross-platform public Python libraries only.
- Small, tested, complete increments; main branch always runnable.
