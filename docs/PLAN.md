# PyModeler Development Plan

Living plan. Updated after every significant increment.

## Current Status (2026-11-28)

Phase 0–4 complete. Phase 5 foundations in progress.

**Just completed:**
- Sheet-metal richer flat-pattern helpers: `bend_deduction`, `compute_flat_length_from_outside`, `generate_flat_pattern_polyline` (linear-chain 2D points + segment annotations). Fully tested.

**Previously completed highlights:**
- Lightweight constraint solver: midpoint, collinear, residual reporting + rough dof_estimate.
- Minimal flat-length helper (`compute_flat_length`).
- Faceted STEP export stub.
- Canvas dimension leaders (arrows, extensions, radial).
- Shell openings with rim walls, Boolean offset path.
- Ordinate groups, badge polish, viewport picking polish.
- DXF I/O including dimensions, nesting, toolpath stubs, configurations, assemblies, etc.

## Immediate Next Priorities (Phase 5)

1. Tangent constraint residual (line-circle or circle-circle) in the lightweight solver.
2. Further linear dimension line alignment on canvas.
3. True arc sampling in flat-pattern polyline (optional).
4. CAM toolpaths beyond stubs / more mate types (later).

## Architecture Notes

- Core data models are schema-validated JSON (schemas/).
- UI is PyQt6.
- Constraint solving uses scipy.optimize.least_squares (optional dependency; graceful degrade).
- Sheet-metal helpers are pure Python (math + schema).
- Manufacturing outputs: cut lists, BOM, DXF, faceted STEP, G-code stubs.
- Never break main. Small tested increments only.

## Research Mandate

Before major new areas, document findings in docs/research/ (Fusion 360, Onshape, Mozaik, FreeCAD, SolveSpace, etc.), then update this plan and CHECKLIST, then implement.

Last updated: 2026-11-28 (sheet-metal bend deduction + outside-length + polyline helpers)
