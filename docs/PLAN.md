# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 1: finish the parametric sketch + feature core so a user can create a fully constrained sketch, drive it with parameters, and generate solid features that recompute.

## Recently completed
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis, under/over/fully status, and per-constraint residuals.
- Wired an explicit "Solve" button and status label into the SketchEditorWidget.
- Added live incremental solving while dragging free points on the sketch canvas; entities colored by per-entity residual.
- Improved profile extraction: circles, near-full arcs, arc-discretized loops, nested hole detection.
- Implemented viewport face/edge picking: pure ray-edge and ray-face helpers, ViewportWidget selection modes, multi-select, cycle, box select, and property-panel string export.

## Near-term plan
1. Stronger assembly mates (fastened, planar).
2. Manufacturing drawing polish.
3. Continue small, tested increments on manufacturing helpers only after the sketch solver is solid in the UI.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-20 (viewport face/edge picking implemented).
