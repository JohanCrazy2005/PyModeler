# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 1: finish the parametric sketch + feature core so a user can create a fully constrained sketch, drive it with parameters, and generate solid features that recompute.

## Recently completed
- Lightweight 2D constraint solver (scipy.optimize.least_squares) covering the most common constraints and driving dimensions. Attached as `Sketch.solve()`.

## Near-term plan
1. Complete the constraint solver residual set (tangent, angle, arc endpoints, etc.) per research/constraint-solver-stub.md.
2. Add proper DOF / conflict reporting.
3. Integrate solving into the sketch canvas / editor for interactive feedback.
4. Ensure extrude/revolve consume solved profiles reliably.
5. Continue small, tested increments on manufacturing helpers only after the sketch solver is solid.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-19 (constraint solver foundation).
