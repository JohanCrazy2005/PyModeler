# PyModeler Checklist

Living status of implementation against the CAD/CAM goal (see GOAL.md and research/feature-inventory.md).

## Phase 0 – Foundation
- [x] Project skeleton, PyQt6 shell, JSON schemas for Mesh/Scene
- [x] Mesh primitives + validation
- [x] Scene / transforms / undo stack
- [x] Viewport (moderngl) + camera
- [x] CI (pytest + offscreen Qt)
- [x] Parameters / ParameterStore
- [x] Sketch data model + schema (point, line, circle, arc, constraints, dimensions)
- [x] Feature history / timeline data model
- [x] Part, Assembly, Configurations schemas + models
- [x] Cut list, BOM, materials, nesting stubs
- [x] Sheet metal, joinery, toolpath / G-code stubs

## Phase 1 – Parametric Core (Sketch + Features)
- [x] Sketch entity builders + serialization
- [x] Basic constraint types in schema (horizontal, vertical, coincident, parallel, perpendicular, equal, equal_radius, tangent, midpoint, collinear, concentric, …)
- [x] Constraint solver (scipy least_squares + DOF analysis)
- [x] Feature creation dialogs (Extrude, Sweep, Loft, Pattern)
- [x] FeatureTreeWidget + PropertyPanel wired into MainWindow (live edit, rollback, suppress)
- [x] Open SketchEditor from feature-tree context menu (Edit Sketch)
- [x] Expand creation dialogs with more parameters (Extrude operation/start_offset/symmetric/direction; Sweep path type + points + arc/spline controls + control-point editor + closed-path; Loft guide rails + resample_method + ruled + end-condition stubs)
- [x] Loft resampling (arc_length / uniform) + ruled mode (straight connections) + end-condition stubs
- [x] Wire remaining feature types into Create menu (Revolve, Hole, Fillet, Chamfer, Shell) + expanded Extrude/Sweep/Loft/Pattern dialogs
- [x] FeatureHistory active/rollback helpers (get_active_count, active_features, recompute_meshes)

## Phase 2 – Assemblies & Manufacturing
- [x] Assembly + basic mates
- [x] Cut list / BOM generation
- [x] Nesting job + preview
- [x] Sheet metal rules + flat pattern
- [x] Joinery rules library
- [x] Toolpath generation + G-code export stubs
- [x] Improved assembly mates (fastened, planar, cylindrical — 0/1/2/3-DOF solver with projection)

## Phase 3 – Polish & Advanced
- [x] Edge-highlight shader path (VAO, MVP, edge_color uniforms)
- [x] Shop drawings / DXF exporter with simple HLR
- [x] Residual visualization / stock picker
- [x] Robust mesh plane-slice + chaining for projected sections (analytic surfaces still require geometry kernel)
- [x] Richer shop drawings (orthographic projections + multi-view DXF export; section segments chained into continuous polylines; occlusion-aware HLR via depth banding; per-instance assembly DXF layers including silhouette; true analytic sections still require kernel)
- [x] Silhouette / outline edges for orthographic shop drawings (mesh normal-based detection; pure profile + classic straddling)
- [x] Simple HLR for orthographic shop drawings (visible edges = front-facing face edges; hidden = remainder; DXF layers)
- [x] Further GL polish (geometry-shader constant-width lines)
- [x] Optional section hatching in shop-drawing DXF (ANSI31 on closed mesh-section loops; SECTION_HATCH layer)
- [ ] Analytic STEP surfaces (requires geometry kernel)

Last updated: 2026-12-30 (section hatch in shop drawings).
