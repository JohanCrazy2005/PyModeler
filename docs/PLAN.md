# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 1: finish the parametric sketch + feature core so a user can create a fully constrained sketch, drive it with parameters, and generate solid features that recompute.

## Recently completed
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis, under/over/fully status, and per-constraint residuals.
- Wired an explicit "Solve" button and status label into the SketchEditorWidget; canvas colors entities according to global constraint status.

## Near-term plan
1. Add live solving feedback while dragging geometry on the sketch canvas.
2. Ensure extrude/revolve consume solved profiles reliably (better closed-profile extraction).
3. Continue small, tested increments on manufacturing helpers only after the sketch solver is solid in the UI.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-20 (real constraint solver + Solve button / status badges in sketch editor).
