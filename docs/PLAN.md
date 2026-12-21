# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 2 / early Phase 3: assemblies and manufacturing helpers are solid; residual overlay UI complete; next true residual volume analysis.

## Recently completed
- Residual mesh overlay UI: Manufacturing menu action computes four-corner prism residual mesh, adds schema-validated SceneObject, and sets viewport stock overlays.
- Optional manifold3d Boolean kernel already integrated (preferred engine when present); status reporter + tests.
- Residual-aware rest machining: `compute_rest_residuals` + `compute_residual_mesh` (corner prisms), residual-only G-code paths in ToolpathJob.generate(), MultiSetupProgram tool-change comments + round-trip gcode restore.
- Parametric transform helpers wired into viewport gizmo.
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis.
- Stronger assembly mates (fastened, planar, cylindrical).
- Manufacturing drawing polish.

## Near-term plan
1. True residual volume analysis against an explicit stock model.
2. More robust parametric transform (non-uniform scale + re-solve).
3. Continue small, tested increments on manufacturing helpers.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-21 (residual overlay UI + manifold3d marked complete).
