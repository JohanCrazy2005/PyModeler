# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 1: finish the parametric sketch + feature core so a user can create a fully constrained sketch, drive it with parameters, and generate solid features that recompute.

## Recently completed
- Extended lightweight 2D constraint solver with circle-circle tangent (external/internal), symmetric, offset, and arc-endpoint coincidence residuals.

## Near-term plan
1. Add proper DOF / conflict reporting via Jacobian rank + per-constraint residual norms.
2. Integrate solving into the sketch canvas / editor for interactive feedback.
3. Ensure extrude/revolve consume solved profiles reliably.
4. Continue small, tested increments on manufacturing helpers only after the sketch solver is solid.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-20 (circle-circle tangent, symmetric, offset, arc coincidence).
