# STEP Export Research (Faceted Stub)

**Date**: 2026-11-28

## Sources
- ISO 10303-21 clear-text encoding examples (Wikipedia, FreeCAD, OpenCascade samples)
- Faceted BREP / triangulated solid discussions (Autoconverter, BREP.io notes, stltosolid fallback path)
- Existing pure-Python writers (stepfg for extruded polygons, cad3d-ir-step mesh path)

## Findings
Major CAD systems exchange solids via STEP (AP203/AP214/AP242). Full analytic B-Rep requires a geometry kernel (OCCT, etc.).

For mesh-origin geometry the practical pure-Python approach is a **faceted BREP stub**:
- Header + product definition structure
- CARTESIAN_POINT entities for vertices
- POLY_LOOP / FACE_OUTER_BOUND / FACE for each triangle
- CLOSED_SHELL + MANIFOLD_SOLID_BREP + ADVANCED_BREP_SHAPE_REPRESENTATION

This produces a readable ISO-10303-21 file that documents the mesh and can be opened by some viewers. It is **not** a watertight analytic solid and will be replaced when a kernel is available.

## Update (2026-12-17)
Replaced simple POLY_LOOP faces with proper EDGE_LOOP topology:
- VECTOR + LINE between consecutive vertices
- EDGE_CURVE + ORIENTED_EDGE for each boundary edge
- EDGE_LOOP / FACE_OUTER_BOUND / FACE

This remains a pure-Python faceted stub but improves CAD importer recognition of the solid topology. True analytic surfaces still require a geometry kernel.

## Implementation Priority
1. Pure-Python `export_mesh_to_step(mesh, path)` writing the structure above.
2. Unit test that a simple cube Mesh produces a file starting with `ISO-10303-21;` and containing the expected vertex count and FACE entities.
3. Wire into `io/__init__.py`.
4. Mark the checklist item as done (stub level).

This matches the NEXT_STEPS guidance: “optional pure-Python faceted STEP stub possible”.
