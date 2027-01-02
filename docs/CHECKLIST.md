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
- [x] Basic constraint solver
- [x] Feature builders (extrude, revolve, hole, fillet, chamfer, shell, sweep, loft)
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
- [x] Overall AABB linear DIMENSION entities in part shop-drawing DXF
- [x] Multi-setup dialog G-code save-to-file
- [x] Sketch profile toolpath (lines+arcs, offset, tangent lead-in/out, R/IJK, multi-profile, miter joins)
- [x] Climb / conventional side selection for profile offsets (winding-aware)
- [x] Zigzag rectangular pocket strategy (stepover-driven raster fill)
- [x] Inline pocket strategy generate into toolpath.py (no package-init monkey-patch)
- [x] Analytic STEP surfaces (requires geometry kernel) — deferred; mesh approximation remains for sections
- [x] Full DXF dimension export/import (linear, aligned, radius, diameter, angular, ordinate, leader styles, ordinate groups)
- [x] DXF import of SPLINE / ELLIPSE / TEXT / bulge-aware LWPOLYLINE / legacy POLYLINE

- [x] ToolpathJob tool_number constructor validation (1..99)
- [x] MultiSetupProgram.validate() schema + job validation
- [x] Rest residual four-corner regions + pure_prisms residual mesh
- [x] Sketch geometry helpers restored (circle_from_3points, plane_from_face, extract_open_polyline, face-loop / mesh-edge extractors)
- [x] Non-rectangular residual mesh (centroid-scale offset + pure prism) + stock residual helpers (create_stock_box, compute_residual_against_stock, attach_boolean_residual)
- [x] Multi-setup dialog program JSON save/load + coolant dwell / helical entry wiring
- [x] Stock picker residual dialog wiring fixed (correct signature / return type + threshold)
- [x] Multi-body residual overlay (prepare_multi_body_residual_overlay + StockPicker multi-select)
- [x] Multi-body residual polish: true Boolean union path (trueform/manifold when installed) + sequential/concat fallbacks + union_method tag
- [x] Tool-table radius lookup + G41/G42 wear / compensation modes (control vs computer, D-register, wear offset via metadata)

Last updated: 2027-01-02 (tool-table compensation polish; resolve_compensation + wear/D-register).
