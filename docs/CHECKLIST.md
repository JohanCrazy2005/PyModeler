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
- [x] Core package imports cleanly

## Phase 1 – Parametric Core
- [x] Persist new sketches into active Part (XY / face)
- [x] Sketch schema + data model
- [x] Basic 2D sketch editor UI
- [x] Parameter / variables system
- [x] Extrude feature (real mesh from profiles)
- [x] Feature history / timeline data model (includes sketch placeholders)
- [x] Revolve, Sweep, Loft features
- [x] Fillet / Chamfer / Shell / Hole
- [x] Pattern features
- [x] Constraint solver stub
- [x] Feature tree UI (includes sketch placeholder edit / suppress / rename / open editor)

## Phase 2 – Parts, Assemblies & Manufacturing Helpers
- [x] Geometry kernel status reporter (UI Help menu + helper)
- [x] Part model
- [x] Assembly + basic mates
- [x] Cut list generation
- [x] BOM
- [x] Material / stock definitions
- [x] Configurations
- [x] Nesting stub + preview
- [x] Sheet metal rules + bend calculations
- [x] Branched flat-pattern generation + DXF export
- [x] Branched flat-pattern interactive preview dialog
- [x] Base flange feature (schema + mesh from sketch profile + sheet-metal rule thickness)
- [x] Edge-flange features (geometry kernel / mesh core: edge + distance + angle)
- [x] Contour / multi-edge flange features (mesh core: open polyline + distance + uniform angle or optional per-segment angles_deg)
- [x] Contour flange simple flat-pattern strip generation (length × distance rectangle)
- [x] Contour flange flat pattern enriched with corner bend allowances + optional relief notches
- [x] UI support for creating Contour Flange (dialog + Create menu action)
- [x] Sketch-derived open polyline extraction for Contour Flange (Load from selected sketch, viewport edges, or selected face loop with optional break_edge + auto-map selected edge)
- [x] Contour flange flat-pattern interactive preview dialog (Manufacturing menu; uses latest feature or sample)
- [x] PropertyPanel Preview Contour Flat Pattern button (opens dialog for selected contour flange with latest parameters)
- [x] Sheet metal unfold of true B-Rep bodies (optional CadQuery bridge: linear-chain flat length + flat plate + simple folded flange-box approximation + true swept constant-thickness with refined multi-bend radiusArc + sweep + volume verification)
- [x] Joinery rules library (schema + defaults + material/thickness suggestion)
- [x] Joinery Rules viewer / suggester dialog (Manufacturing menu)
- [x] Joinery Rules persistence (save/load JSON) + simple add/remove in dialog
- [x] Joinery Rules in-dialog editing of individual rule fields
- [x] Joinery Rules duplicate selected rule (new id + unique " (copy)" name)
- [x] Joinery Rules bulk import (import_rules: add/overwrite/skip by name, optional skip_invalid, single validation + rollback)
- [x] Joinery Rules dialog bulk import UI (Import Rules… file of JSON list + Paste JSON… with overwrite prompt + summary)
- [x] Joinery Rules export as plain JSON list (Export Rules… for round-trip with import)
- [x] Joinery Rules fastener position suggestion (compute_fastener_positions + suggest_fastener_positions from spacing/edge_distance)
- [x] Joinery Rules UI preview of fastener positions (Preview Positions… button in dialog; display-unit aware)
- [x] Joinery Rules auto-generate Hole features from edge + rule (generate_hole_features + Generate Holes… button; adds to active Part when available)
- [x] Joinery Rules viewport edge selection → generate holes directly (Generate from Edge… button; uses selected mesh edge length/start/direction)
- [x] Joinery Rules multi-edge chain support (path-length polyline placement for open chains)
- [x] Joinery Rules closed-loop support (perimeter placement on simple closed edge cycles)


## Phase 3 – Viewport & Interaction
- [x] moderngl viewport basics (grid, axes, meshes) + toolpath/stock overlay drawing
- [x] Camera orbit / pan / zoom (polished: right=orbit, middle=pan, wheel=zoom)
- [x] Robust edge / face picking (helpers + mouse wiring, multi-select, box, cycle, highlight)
- [x] Transform gizmos that respect parametric intent
- [x] Sketch-on-plane workflow polish
- [x] Property panel docked and wired for live editing of Extrude/Revolve/Hole/Fillet/Chamfer/Shell/Sweep/Loft/Pattern/flange features + sketches (with parameter/function/unit autocomplete + persisted mm/in display unit preference; status bar + dialog spinboxes respect it)
- [x] Display unit preference (mm/in) applied to Contour Flange dialog, Toolpath preview lengths, Joinery rules thickness/labels, and MainWindow status bar
- [x] Toolpath preview feed rate respects display units (mm/min ↔ in/min)
- [x] Toolpath preview plunge feed rate respects display units (mm/min ↔ in/min)
- [x] Toolpath preview spindle speed (RPM) + safe-Z (display-unit aware)
- [x] Toolpath preview tool number (T1–T99) emitted in G-code
- [x] Toolpath coolant mode (none/flood/mist → M07/M08 + M09)
- [x] Toolpath optional coolant dwell (G4 after M07/M08 when dwell > 0)
- [x] Toolpath origin_x / origin_y offsets applied to G-code and exposed in preview UI

## Phase 4 – CAM & Advanced Manufacturing
- [x] Toolpath data model + simple 2.5D generation
- [x] Multi-setup CAM (full MultiSetupProgram with G54-G62 offsets, tool changes, coolant persistence, schema round-trip; MultiSetupDialog exposes per-job coolant selection)
- [x] G-code export stubs (including tangent lead-in/out arcs (G02/G03 choice) for sketch profiles, multi-profile support)
- [x] Rest machining concepts
- [x] Stock-driven toolpath from Part (bbox / material / margin via create_toolpath_from_part)
- [x] Helical entry option on ToolpathJob (schema + generate + ToolpathPreviewDialog UI)
- [x] Helical first-plunge only for zigzag/facing strategies + multi-depth pass generation
- [x] Continuous richer strategies (spiral, archimedean, morph) with limited rapids and corner-radius arcs
- [x] STEP export (faceted pure-Python stub; File menu action exports active mesh or sample cube)
- [x] Shop-drawing stub (orthographic three-view DXF with overall dimensions from Part AABB)
- [x] Shop-drawing optional ANSI-style title block (layer TITLEBLOCK, custom fields, toggleable)
- [x] Shop-drawing optional projected mesh edges (orthographic wireframe on views, toggleable)
- [x] Shop-drawing respects display unit preference (mm/in scaling)
- [x] Shop-drawing dimension texts include unit suffixes (mm/in formatting)
- [x] Shop-drawing optional scale bar (display-unit aware ticks + unit caption)
- [x] Shop-drawing optional simple section view stub (AABB cut rectangle + cutting-plane indicators + label)
- [x] Shop-drawing optional isometric view (simple 30-degree edge projection, toggleable)
- [x] Shop-drawing optional center lines on orthographic views (CENTER layer, toggleable)

## Quality Gates
- [x] All major modules validate against JSON schemas
- [x] Tests pass before every push
- [x] Living docs (CHECKLIST, PLAN, NEXT_STEPS) kept current
