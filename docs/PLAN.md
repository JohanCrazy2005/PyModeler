# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 2 / early Phase 3: assemblies and manufacturing helpers are solid; rest machining polish complete; next optional Boolean kernel.

## Recently completed
- Residual-aware rest machining: `compute_rest_residuals` + `compute_residual_mesh` (corner prisms), residual-only G-code paths in ToolpathJob.generate(), MultiSetupProgram tool-change comments + round-trip gcode restore.
- Parametric transform helpers wired into viewport gizmo.
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis.
- Stronger assembly mates (fastened, planar, cylindrical).
- Manufacturing drawing polish.

## Near-term plan
1. Optional manifold3d Boolean kernel.
2. Residual mesh overlay in the viewport / property panel.
3. Continue small, tested increments on manufacturing helpers.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-21 (rest machining residual regions + multi-setup polish).
