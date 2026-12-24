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
- [x] DXF / STEP export stubs

## Phase 1 – Parametric Core (Sketch + Features)
- [x] Sketch entity builders + serialization
- [x] Basic constraint types in schema (horizontal, vertical, coincident, parallel, perpendicular, equal, equal_radius, tangent, midpoint, collinear, concentric, …)
- [x] Lightweight 2D constraint solver (scipy least_squares) — horizontal, vertical, coincident, parallel, perpendicular, equal length, midpoint, collinear, concentric, equal_radius, tangent (line-circle + circle-circle external/internal), equal_distance, symmetric, offset + driving length/radius/distance/angle dimensions + arc endpoint coincidence
- [x] DOF analysis / under-over-constrained feedback (Jacobian rank)
- [x] Sketch editor UI improvements (constraints toolbar, dimensioning, visual badges + Solve button/status)
- [x] Extrude / Revolve / Hole / Fillet / Chamfer / Shell / Sweep / Loft / Pattern features (mesh-based)
- [x] Feature tree UI + rollback

## Phase 2 – Assemblies & Manufacturing
- [x] Assembly + basic mates
- [x] Cut list / BOM generation
- [x] Nesting job + preview
- [x] Sheet metal rules + flat pattern
- [x] Joinery rules library
- [x] Toolpath generation + G-code export stubs
- [x] Improved assembly mates (fastened, planar, cylindrical — 0/1/2/3-DOF solver with projection)
- [x] Better manufacturing drawings / dimensioned outputs (sheet border, non-overlapping iso/section layout, scale bar, centerlines, title block)

## Phase 3 – Polish & Advanced
- [x] Viewport entity picking improvements (edge/face ray pick, multi-select, cycle, box select; headless-testable helpers + ViewportWidget)
- [x] Parametric transform that updates sketches
- [x] Rest machining / multi-setup CAM polish
- [x] Optional manifold3d Boolean kernel
- [x] Real-time sketch solving feedback in UI (explicit Solve button + live drag solving + residual coloring)
- [x] Improved profile extraction for extrude/revolve (circles, arcs, nested holes)
- [x] True residual volume analysis against an explicit stock model (Boolean cut + AABB fallback)
- [x] Full mesh draw path consuming object materials + residual overlays
- [x] Trueform preference reporting + packaging polish (optional extras)
- [x] Wire residual overlay action + object material assignment UI into draw path
- [x] Basic lighting + selection highlighting on the triangle draw path
- [x] Non-rectangular residual mesh via profile offset (compute_nonrect_residual_mesh)
- [x] Optional edge highlighting in the line draw path (get_line_batch_summary / highlight_edge_count)
- [x] UI wiring of non-rectangular residual overlay (Manufacturing → Show Non-Rect Residual Overlay…)
- [x] Deeper Boolean residual UI helpers (stock model picker candidates + prepare overlay)
- [x] Viewport lighting presets (neutral / studio / outdoor / flat) exposed on ViewportWidget and included in draw-batch summaries
- [x] Wire non-rect residual into rest-machining toolpaths / overlays (compute_nonrect_residual_mesh → residual body for ToolpathJob)
- [x] Optional stock picker dialog in main window (Manufacturing → Stock Picker… uses list_stock_mesh_candidates + prepare_boolean_residual_overlay)
- [x] Line-path visual options: edge thickness by selection, screen-space line width preference, configurable highlight width (get_line_batch_summary reports widths + highlight_edge_count; headless-safe)
- [x] Wire line-width / highlight options into MainWindow View menu (checkable toggles + width dialogs; status bar feedback)
- [x] QSettings persistence for View menu line-width / highlight preferences (load on startup, save on change)
- [x] Preferences dialog with line-width spinboxes (View → Preferences…; QDoubleSpinBox + QSettings)
- [x] Deeper residual visualization: volume labels + wireframe overlay preference on ViewportWidget residual overlays (get_residual_overlay_state reports volume/volume_label/wireframe; alpha clamped)
- [x] Actual edge highlight shader path (GLSL sources + moderngl compilation attempt in initializeGL; headless-safe status reporter)
- [x] Richer shop-drawing section views (ANSI-style 45° hatching + dimensioned width/height labels on the section AABB)
- [x] Residual wireframe toggle in Manufacturing menu (calls set_residual_wireframe; QSettings persistence)
- [x] Feature creation dialogs (Sweep / Loft / Pattern) + parametric rebuild wiring into Part / scene
- [x] Wire FeatureTreeWidget + PropertyPanel into MainWindow for live editing / rollback

## Immediate next
See NEXT_STEPS.md (feature tree + property panel wired; next is optional SketchEditor launch from tree).
