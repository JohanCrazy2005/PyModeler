# PyModeler Plan

Living high-level plan. See CHECKLIST.md for detailed status and NEXT_STEPS.md for immediate work.

## Phase 0 – Foundation (complete)
Repository skeleton, JSON schemas for Mesh/Scene, validated core types, PyQt6 shell, CI.

## Phase 1 – Parametric Core (complete)
Sketches (full model restored), parameters, Extrude/Revolve/Hole, feature history, basic fillet/chamfer, constraint solver (incl. equal_radius, symmetric, equal_distance, and offset residuals).

## Phase 2 – Parts, Assemblies & Manufacturing Helpers (complete)
Part model, assemblies + mates, cut lists, BOM, materials, configurations, joinery rules library,
multi-component / multi-body edge selection and hole generation (including correct per-Part local placement of centers and directions).

## Phase 3 – Drawings & Export (complete)
Shop drawings (ortho + iso), DXF export, STEP export stub (faceted with shared EDGE_CURVE topology).

## Phase 4 – CAM & Advanced Manufacturing (mostly complete)
Toolpath model, multi-setup CAM, stock-driven helpers, facing/rough/finish, helical entry, lead arcs,
simple rest-machining residual radial inset for finish passes.
Body mesh AABB helpers now available (use in place of sketch extents). Remaining optional items: full B-Rep sheet-metal unfold (status + pure-Python rectangular + shaped path-following + multi-body shaped flat-preview meshes exposed in UI; CadQuery sweep + volume check present), true residual volume analysis, true analytic STEP/B-Rep writer.

## Ongoing / Future
- Performance and large-assembly handling
- Full constraint solver (residuals for equal_distance and offset complete)
- Deeper integration with optional geometry kernels (CadQuery, OpenCASCADE bindings) for analytic B-Rep
- Richer shop drawings and manufacturing outputs
- Collaboration-ready persistence (already schema-driven)

Progress is incremental. Always update CHECKLIST and NEXT_STEPS after a push.
