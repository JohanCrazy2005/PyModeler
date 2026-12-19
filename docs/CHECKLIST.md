# PyModeler Checklist

Living status of implementation against the vision in GOAL.md.
Mark items as they are completed and tested.

## Phase 0 – Foundation
- [x] Public repository + project skeleton
- [x] JSON Schemas for Mesh and Scene
- [x] Validated Mesh class + primitives
- [x] Scene / SceneObject with transforms
- [x] PyQt6 main window shell
- [x] Automated tests + GitHub Actions CI

## Phase 1 – Parametric Core
- [x] Persist new sketches into active Part (XY / face)
- [x] Sketch schema + data model
- [x] Basic 2D sketch editor UI
- [x] Parameter / variables system
- [x] Extrude feature (real mesh from profiles)
- [x] Feature history / timeline data model (includes sketch placeholders)
- [x] Revolve feature
- [x] Hole feature
- [x] Fillet / Chamfer stubs
- [x] Constraint solver stub + visual feedback (convenience methods on Sketch now present; solver usable; equal_radius + symmetric + equal_distance + offset residuals complete; full Sketch model restored)

## Phase 2 – Parts, Assemblies & Manufacturing Helpers
- [x] Geometry kernel status reporter (UI Help menu + helper)
- [x] Part model
- [x] Assembly + basic mates
- [x] Cut list generation
- [x] BOM
- [x] Material / stock definitions
- [x] Configurations
- [x] Joinery rules library + HoleFeature generation from edges
- [x] Multi-component edge selection for joinery
- [x] Multi-body joinery hole generation (world-space centers across SceneObjects; holes placed into each SceneObject's Part with world→local center and direction transforms)
- [x] Joinery auto-thickness from body AABB + display-unit thickness filter in dialog
- [x] Joinery auto-thickness from selected faces (falls back to body AABB when single planar face)

## Phase 3 – Drawings & Export
- [x] Shop drawings (orthographic + optional isometric, center lines)
- [x] DXF export (profiles, dimensions)
- [x] STEP export stub (faceted; now with shared EDGE_CURVE topology across faces for better importer recognition)

## Phase 4 – CAM & Advanced Manufacturing
- [x] Toolpath data model + simple 2.5D generation
- [x] Multi-setup CAM (full MultiSetupProgram with G54-G62 offsets, tool changes, coolant persistence, schema round-trip; MultiSetupDialog exposes per-job coolant selection)
- [ ] Full B-Rep sheet-metal unfold (optional CadQuery path) — status + pure-Python rectangular + shaped path-following + multi-body shaped flat-preview meshes now in Manufacturing menu; sweep + volume check available when CadQuery present
- [x] Rest machining / residual analysis polish (simple residual radial inset + G-code comment when previous_tool_diameter > current; true volume residual still optional)
- [ ] True analytic STEP / B-Rep writer

## Ongoing
- [x] Research notes under docs/research/ before major features
- [x] Body mesh AABB helpers (Mesh.get_aabb / get_thickness_estimate + Part wrappers) for replacing sketch-extent fallbacks
- [x] AABB helpers wired into CAM stock sizing, shop-drawing extents, and cut-list bounding boxes
- [x] Joinery auto-thickness, CAM stock sizing, and shop-drawing extents routed through shared AABB helpers (sketch fallback only when no body)
- [ ] Performance / large assembly handling
- [ ] Full constraint solver (helpers + equal_radius + symmetric + equal_distance + offset residuals complete; remaining: better redundancy reporting polish, UI visual feedback for equal_distance / symmetric / offset)
