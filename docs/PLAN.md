# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 1: finish the parametric sketch + feature core so a user can create a fully constrained sketch, drive it with parameters, and generate solid features that recompute.

## Recently completed
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis, under/over/fully status, and per-constraint residuals.
- Wired an explicit "Solve" button and status label into the SketchEditorWidget.
- Added live incremental solving while dragging free points on the sketch canvas; entities colored by per-entity residual.

## Near-term plan
1. Ensure extrude/revolve consume solved profiles reliably (better closed-profile extraction for circles/arcs).
2. Viewport picking for features.
3. Continue small, tested increments on manufacturing helpers only after the sketch solver is solid in the UI.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-20 (live drag solving + residual entity coloring).
