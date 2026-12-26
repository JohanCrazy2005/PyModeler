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

## Phase 2 – Assemblies & Manufacturing
- [x] Assembly + basic mates
- [x] Cut list / BOM generation
- [x] Nesting job + preview
- [x] Sheet metal rules + flat pattern
- [x] Joinery rules library
- [x] Toolpath generation + G-code export stubs
- [x] Improved assembly mates (fastened, planar, cylindrical — 0/1/2/3-DOF solver with projection)

## Phase 3 – Polish & Advanced
- [ ] True projected section geometry (requires geometry kernel)
- [x] Wire compiled edge shader into real QOpenGLWidget paint path (edge buffer prepared and glDrawArrays issued when context current)
- [x] Persistent edge VAO across frames + MVP / edge_color uniform upload
- [x] Multi-pass edge colors (base vs selection) on edge-highlight path
- [x] Deeper Boolean residual UI refinements (threshold filter + volume label + color/alpha in StockPicker)
- [x] Deeper joinery integration (auto-suggest material category + edge length from selection)
- [x] Expand creation dialogs with more parameters (Extrude now includes operation, start_offset, symmetric, direction; Sweep path type + path points + arc-specific controls + spline segments + control-point editor helper + closed-path option; Loft guide rails + closed guide-rail option)
- [ ] True analytic surfaces in STEP export (geometry kernel)

Last updated: 2026-12-26 (added closed guide-rail option to LoftFeature + LoftDialog; wired functional loft creation).
