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
- [x] Lightweight 2D constraint solver (scipy least_squares) — horizontal, vertical, coincident, parallel, perpendicular, equal length, midpoint, collinear, concentric, equal_radius, tangent (line-circle), equal_distance + driving length/radius/distance/angle dimensions
- [ ] Full constraint set (circle-circle tangent, symmetric, offset, arc endpoint coincidence)
- [ ] DOF analysis / under-over-constrained feedback (Jacobian rank)
- [ ] Sketch editor UI improvements (constraints toolbar, dimensioning, visual badges)
- [x] Extrude / Revolve / Hole / Fillet / Chamfer / Shell / Sweep / Loft / Pattern features (mesh-based)
- [x] Feature tree UI + rollback

## Phase 2 – Assemblies & Manufacturing
- [x] Assembly + basic mates
- [x] Cut list / BOM generation
- [x] Nesting job + preview
- [x] Sheet metal rules + flat pattern
- [x] Joinery rules library
- [x] Toolpath generation + G-code export stubs
- [ ] Improved assembly mates (fastened, planar, etc.)
- [ ] Better manufacturing drawings / dimensioned outputs

## Phase 3 – Polish & Advanced
- [ ] Viewport entity picking improvements
- [ ] Parametric transform that updates sketches
- [ ] Rest machining / multi-setup CAM polish
- [ ] Optional manifold3d Boolean kernel
- [ ] Real-time sketch solving feedback in UI

## Immediate next
See NEXT_STEPS.md.
