# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 3 polish: trueform packaging / preferred-engine reporting and residual+material draw-path UI wiring are done; next is basic lighting / selection highlighting on the triangle draw path.

## Recently completed
- Trueform packaging polish: preferred_boolean_engine + preferred_engine in kernel status; optional [boolean] extra.
- Residual overlay action wires set_object_material into the mesh draw path; View → Assign Material presets.
- Full mesh draw path: ViewportWidget.paintGL / initializeGL / _draw_lines + headless `_collect_draw_batches` / `get_draw_batch_summary` that consume object_materials and residual overlays (simple shaded triangles + alpha).
- Viewport material assignment: hex_to_rgb + ViewportMaterial + set_object_material so schema Material colors and explicit RGB/alpha can be attached to scene objects (headless-safe).
- Deeper residual volume integration into rest-machining toolpaths: `extract_clearing_regions_from_mesh` + `attach_boolean_residual` so `ToolpathJob.generate()` prefers Boolean residual body AABBs when available.
- Viewport residual mesh rendering polish: semi-transparent overlay material (color + alpha) stored on ViewportWidget and applied by the residual overlay action.
- Robust parametric transform: non-uniform scale of unlocked sketch entities + automatic constraint re-solve via `sketch.solve()`.
- True residual volume analysis against explicit stock: `create_stock_box` + `compute_residual_against_stock` (Boolean cut with AABB fallback).
- Residual mesh overlay UI: Manufacturing menu action computes four-corner prism residual mesh, adds schema-validated SceneObject, and sets viewport stock overlays.
- Optional manifold3d Boolean kernel already integrated (preferred engine when present); status reporter + tests.
- Residual-aware rest machining: `compute_rest_residuals` + `compute_residual_mesh` (corner prisms), residual-only G-code paths in ToolpathJob.generate(), MultiSetupProgram tool-change comments + round-trip gcode restore.
- Parametric transform helpers wired into viewport gizmo.
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis.
- Stronger assembly mates (fastened, planar, cylindrical).
- Manufacturing drawing polish.

## Near-term plan
1. Basic lighting / selection highlighting on the new triangle draw path.
2. Small manufacturing polish (non-rect residual profile offset if desired).

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-22 (trueform polish + residual/material UI wiring).
