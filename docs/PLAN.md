# PyModeler Plan (Living)

High-level roadmap. Detailed task queue lives in NEXT_STEPS.md; completion tracking in CHECKLIST.md.

## Current status (2026-11-29)
- Phases 0–4 complete (sketching, parametric features, parts/assemblies, manufacturing helpers, viewport, advanced features, canvas/dimension polish, basic STEP stub).
- Phase 5 in progress:
  - Lightweight constraint solver: horizontal, vertical, coincident, parallel, perpendicular, equal, fixed, midpoint, collinear, **tangent** (line–circle + external circle–circle + **internal** circle–circle via parameters), **concentric**, residual reporting, dof_estimate, **Jacobian-rank under/over/fully status**, **free arc start/end angles** + driving sweep dimension, **arc endpoint coincidence residuals** (point↔arc-end via parameters).
  - Sheet-metal: rule store, bend allowance, minimal flat-length helper.
  - Pure-Python faceted STEP export stub.

## Near-term Phase 5 priorities
1. Richer sheet-metal flat pattern (true arcs / multi-flange).
2. Optional: start isolating which constraints are redundant (QR / null-space based residual pruning).
3. CAM toolpaths beyond stubs; more assembly mate types.

## Architecture constraints (unchanged)
- PyQt6 UI, JSON Schema validation for all major data modules, cross-platform public Python libraries only.
- Small, tested, complete increments; main branch always runnable.
