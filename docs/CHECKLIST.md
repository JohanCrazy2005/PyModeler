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
- [x] Basic constraint types in schema
- [x] Constraint solver (scipy least_squares + DOF analysis)
- [x] Feature creation dialogs (Extrude, Sweep, Loft, Pattern, Revolve, Hole, Fillet, Chamfer, Shell)
- [x] FeatureTreeWidget + PropertyPanel wired into MainWindow
- [x] Open SketchEditor from feature-tree context menu (Edit Sketch)
- [x] Expand creation dialogs with more parameters
- [x] Loft resampling + ruled mode + end-condition stubs
- [x] Wire remaining feature types into Create menu + expanded dialogs
- [x] FeatureHistory active/rollback helpers

## Phase 2 – Assemblies & Manufacturing
- [x] Assembly + basic mates
- [x] Cut list / BOM generation
- [x] Nesting job + preview
- [x] Sheet metal rules + flat pattern
- [x] Joinery rules library
- [x] Toolpath generation + G-code export stubs
- [x] Improved assembly mates

## Phase 3 – Polish & Advanced
- [x] Edge-highlight shader path
- [x] Shop drawings / DXF exporter with simple HLR
- [x] Residual visualization / stock picker
- [x] Robust mesh plane-slice + chaining for projected sections
- [x] Richer shop drawings (orthographic + multi-view DXF; occlusion HLR; assembly layers)
- [x] Silhouette / outline edges for orthographic shop drawings
- [x] Simple HLR for orthographic shop drawings
- [x] Further GL polish (geometry-shader constant-width lines)
- [x] Section area computation + DXF labels for closed loops (mesh approximation)
- [x] Near-circular section loop detection → DXF CIRCLE (mesh approximation)
- [x] Multi-setup dialog G-code save-to-file
- [x] Sketch profile toolpath (lines+arcs, offset, tangent lead-in/out, R/IJK, multi-profile, miter joins)
- [x] Climb / conventional side selection for profile offsets (winding-aware)
- [x] Zigzag rectangular pocket strategy (stepover-driven raster fill)
- [x] Inline pocket strategy generate into toolpath.py (no package-init monkey-patch)
- [ ] Analytic STEP surfaces (requires geometry kernel)
- [x] Robust mesh plane-slice preferring trimesh when available

Last updated: 2027-01-01 (trimesh-preferred mesh plane-slice for projected sections).
