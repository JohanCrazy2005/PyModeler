# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 1: finish the parametric sketch + feature core so a user can create a fully constrained sketch, drive it with parameters, and generate solid features that recompute.

## Recently completed
- Added Jacobian-rank based DOF estimate, under/over-constrained status, and per-constraint residual norms to the sketch solver.

## Near-term plan
1. Integrate solving into the sketch canvas / editor for interactive feedback using the new constraint_status and residual data.
2. Ensure extrude/revolve consume solved profiles reliably.
3. Continue small, tested increments on manufacturing helpers only after the sketch solver is solid.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-20 (Jacobian-rank DOF analysis + per-constraint residuals).
