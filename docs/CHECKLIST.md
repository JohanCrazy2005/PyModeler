# PyModeler Development Checklist

Living checklist. Mark [x] when complete and tested.

## Phase 0 \u2013 Foundation
- [x] Repo structure, schemas/, src/, tests/, docs/
- [x] JSON Schema validation infrastructure
- [x] Basic Sketch / Point / Line models
- [x] Parameter store

## Phase 1 \u2013 Sketching + Parametric Features
- [x] Sketch entities (point, line, circle, arc, rectangle)
- [x] Constraints + dimensions (schema + basic solver stub)
- [x] Extrude / Revolve features + mesh generation
- [x] FeatureHistory + recompute
- [x] Sketch canvas tools (select, draw modes, snap, multi-select, box select)
- [x] Canvas constraint + dimension badges

## Phase 2 \u2013 Parts, Assemblies, Manufacturing Helpers
- [x] Part model + materials / stock
- [x] Cut list / BOM
- [x] Assembly mates
- [x] Configurations
- [x] DXF I/O (ezdxf) including dimensions

## Phase 3 \u2013 Viewport + Direct Modeling
- [x] Viewport essentials (axes, views, shading, orthographic)
- [x] Selection + outline highlight
- [x] Gizmo (translate/rotate/scale) with parametric intent
- [x] Viewport edge/face picking

## Phase 4 \u2013 Advanced Features + Polish
- [x] Hole / Fillet / Chamfer / Shell features (stubs \u2192 basic mesh)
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

## Phase 5 \u2013 Later
- [x] Lightweight constraint solver improvements (midpoint, collinear, residual reporting + dof_estimate)
- [x] Sheet metal unfold (minimal flat-length helper stub)
- [x] Tangent constraint residual (line\u2013circle + circle\u2013circle external)
- [x] Concentric constraint residual (circle/arc centers coincide)
- [x] Internal tangent option for circle\u2013circle (via parameters.internal)
- [x] Jacobian-rank based under/over/fully constrained detection (numerical Jacobian + matrix rank)
- [x] Arc start/end angles as free variables in the solver + driving sweep angle dimension
- [x] Arc endpoint coincidence residuals (point\u2194arc-end, arc-end\u2194arc-end via parameters)
- [x] Full constraint solver (lightweight residual + rank + redundant isolation)
- [x] Improved redundant isolation (contribution-score weighted sequential rank pruning)
- [x] Revolute + slider mate real DOF (axis, value, projection from current pose)
- [x] Coincident mate type (origin alignment)
- [ ] CAM toolpaths beyond stubs / sketch-driven profiles
- [x] Cylindrical + planar mate types (2-DOF Tz+Rz, 3-DOF Tx+Ty+Rz with projection)

Last updated: 2026-11-30 (cylindrical + planar mates)
