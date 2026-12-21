# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 2 / early Phase 3: assemblies and manufacturing helpers are solid; next polish the parametric transform path and CAM stubs.

## Recently completed
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis, under/over/fully status, and per-constraint residuals.
- Wired an explicit "Solve" button and status label into the SketchEditorWidget.
- Added live incremental solving while dragging free points on the sketch canvas; entities colored by per-entity residual.
- Improved profile extraction: circles, near-full arcs, arc-discretized loops, nested hole detection.
- Implemented viewport face/edge picking: pure ray-edge and ray-face helpers, ViewportWidget selection modes, multi-select, cycle, box select, and property-panel string export.
- Stronger assembly mates (fastened, planar, cylindrical) with full DOF motion and projection.
- Manufacturing drawing polish: outer sheet border, non-overlapping isometric + section layout, scale bar, centerlines, title block.

## Near-term plan
1. Parametric transform that updates sketches.
2. Rest machining / multi-setup CAM polish.
3. Continue small, tested increments on manufacturing helpers.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-20 (manufacturing drawing polish + assembly mates marked complete).
