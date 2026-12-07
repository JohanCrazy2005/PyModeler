# PyModeler Development Checklist

Living checklist. Mark [x] when complete and tested.

## Phase 0 – Foundation
- [x] Repo structure, schemas/, src/, tests/, docs/
- [x] JSON Schema validation infrastructure
- [x] Basic Sketch / Point / Line models
- [x] Parameter store

## Phase 1 – Sketching + Parametric Features
- [x] Sketch entities (point, line, circle, arc, rectangle)
- [x] Constraints + dimensions (schema + basic solver stub)
- [x] Extrude / Revolve features + mesh generation
- [x] FeatureHistory + recompute
- [x] Sketch canvas tools (select, draw modes, snap, multi-select, box select)
- [x] Canvas constraint + dimension badges

## Phase 2 – Parts, Assemblies, Manufacturing Helpers
- [x] Part model + materials / stock
- [x] Cut list / BOM
- [x] Assembly mates
- [x] Configurations
- [x] DXF I/O (ezdxf) including dimensions

## Phase 3 – Viewport + Direct Modeling
- [x] Viewport essentials (axes, views, shading, orthographic)
- [x] Selection + outline highlight
- [x] Gizmo (translate/rotate/scale) with parametric intent
- [x] Viewport edge/face picking

## Phase 4 – Advanced Features + Polish
- [x] Hole / Fillet / Chamfer / Shell features (Fillet/Chamfer fully restored: apply_to_mesh calls Mesh.bevel_edges with multi-segment fillet + equal/two-distance/angle chamfer modes)
- [x] Sheet-metal rule + bend allowance
- [x] Rectangular nesting + toolpath / G-code stubs
- [x] Canvas badge polish: visibility toggle, hover highlight, double-click dimension edit, related-entity selection on badge click
- [x] Viewport picking further polish (multi-select Shift, box select, select-other ~, mode keys O/E/T, green entity highlight, multi-hit helpers)
- [x] Improve shell offset quality (true constant-thickness / openings via Boolean)
- [x] Manufacturing drawing polish (dimension groups UI, handle association, group move-together + origin indicator on canvas)
- [x] Canvas badges further polish: proper SVG glyphs, in-place edit, drag badges
- [x] Canvas dimension leader line visualization (axis-aligned for ordinate, straight for others)
- [x] Canvas dimension leaders with arrowheads + extension lines for linear dimensions
- [x] Canvas dimension line connecting extension lines for linear dimensions
- [x] Better radial leaders for radius/diameter dimensions
- [x] Basic STEP import/export (pure-Python faceted mesh stub)

## Phase 5 – Later
- [x] Lightweight constraint solver improvements (midpoint, collinear, residual reporting + dof_estimate)
- [x] Sheet metal unfold (minimal flat-length helper stub)
- [x] Richer flat-pattern representation (true arc sampling for bend zones + optional relief notches)
- [x] Tangent constraint residual (line–circle + circle–circle external)
- [x] Concentric constraint residual (circle/arc centers coincide)
- [x] Internal tangent option for circle–circle (via parameters.internal)
- [x] Jacobian-rank based under/over/fully constrained detection (numerical Jacobian + matrix rank)
- [x] Arc start/end angles as free variables in the solver + driving sweep angle dimension
- [x] Arc endpoint coincidence residuals (point↔arc-end, arc-end↔arc-end via parameters)
- [x] Full constraint solver (lightweight residual + rank + redundant isolation)
- [x] QR / null-space residual pruning (greedy independent-set selection preferring high-contribution residuals)
- [x] Revolute + slider mate real DOF (axis, value, projection from current pose)
- [x] Coincident mate type (origin alignment)
- [x] CAM toolpaths beyond stubs / sketch-driven profiles (profile segments + tangent lead-in arcs + sketch helper)
- [x] Cylindrical + planar mate types (2-DOF Tz+Rz, 3-DOF Tx+Ty+Rz with projection)
- [x] Basic Sweep feature (straight path + polyline path, schema, mesh generation, FeatureHistory integration)

## Phase 6 – Next Capabilities
- [x] Loft feature (multi-profile loft)
- [x] Pattern features (linear / circular / rectangular / path) with full mesh generation, suppress, orient-to-path, arc segments, spline sampling
- [x] True curve path Sweep (arc / cubic spline path via scipy)
- [x] UI property panels for Sweep / Loft / Pattern features
- [x] Interactive creation dialogs / menu actions for Sweep, Loft, and Pattern
- [x] Improved Loft: arc-length profile resampling + start_offset alignment
- [x] Boolean join/cut/intersect applied to Sweep, Loft, and Pattern features during FeatureHistory recompute
- [x] Full CAM toolpath generation restored with tool-radius offset (contour + profile)
- [x] Adaptive stepover for pocket strategies (outer-wall reduced engagement)
- [x] True G41/G42 cutter-radius compensation option (controller-side alternative to precomputed offset)
- [x] Pattern suppress list (optional instance indices to skip)
- [x] Two-direction rectangular pattern (count_x/y, spacing_x/y, direction_x/y, row-major suppress)
- [x] Pattern-on-path (basic polyline sampling, schema + mesh generation)
- [x] Path-pattern: arc support (true circular arcs as path segments via path_segments)
- [x] Improve Boolean robustness (better repair, fallback strategies, volume checks)
- [x] Full multi-section Loft with arc-length resampling, start_offset alignment, and optional guide rails (mesh generation)
- [x] Full B-Rep or better solid kernel integration (optional) – evaluation complete: mesh + optional manifold3d recommended; full OCCT deferred
- [x] Creation dialogs for Revolve and Hole + MainWindow Create menu wiring
- [x] Toolpath preview overlay in the 3D viewport (2D dialog preview remains available)
- [x] Wire 3D toolpath overlay into main UI (Show in 3D Viewport button in ToolpathPreviewDialog + Manufacturing menu)
- [x] Interactive toolpath parameter dialogs (feed, stepover, depth of cut, lead-in/out, adaptive, etc.) with live regenerate
- [x] CAM polish: tool_number on ToolpathJob + proper M05/M06/S M03 tool-change sequences in MultiSetupProgram + create_rough_finish_pair helper
- [x] Stock visualization refinements (filled semi-transparent faces + edges in 3D viewport overlay)
- [x] Multi-body sheet-metal UI polish (interactive QPainter canvas preview of branched flat pattern)
- [x] Interactive flat-pattern canvas further polish (zoom/pan via wheel+drag, arc highlighting, flange dimension labels, fit-view button + double-click reset)
- [x] Basic rest-machining residual calculation (corner residual area + regions for rectangular pockets)
- [x] CAM polish completion: flexible MultiSetupProgram entries, proper M06 Tn sequences, rough/finish pair with rest_machining flag on finish job
- [x] Stock visualization refinements (dimension leader lines + ticks in 3D, multi-body stock overlays)
- [x] Stock dimension text labels (lightweight position + text data for width/height/depth on stock overlays)
- [x] Richer rest-machining residual mesh (pure corner prism Mesh of uncut regions + optional Boolean path)
- [x] Stock dimension labels painted in 3D viewport (QPainter overlay + approximate world-to-screen projection)
- [x] Non-rectangular residual mesh via full stock Boolean (profile offset + swept volume, pure fallback)
- [x] Sheet-metal relief notches on branched flat patterns (optional rectangular reliefs at bend starts for manufacturable cuts)
- [x] Sheet-metal additional corner relief types (round / tear / none / square) on branched flat patterns (pure-Python approximation, schema-aligned with sheet_metal_rule.relief_type)
- [x] Residual visualization overlays in 3D viewport (rest-machining corner boxes stored + painted as semi-transparent magenta polygons via approximate projection)

Last updated: 2026-12-07 (residual visualization overlays)
