# Next Steps

Last updated after adding optional projected mesh edges to shop-drawing DXF export.

## Just Completed
- Extended `io/shop_drawing.py` with optional orthographic projected edges.
- New kwarg on `export_part_shop_drawing`: `include_projected_edges` (default True).
- When enabled and body exists, unique mesh edges are projected to top/front/right views and drawn as LINE entities on VIEWS layer (AABB outlines still drawn).
- Helper `_project_edges` skips degenerate projections; summary now reports unique_edge_count.
- Tests cover default (LINE present), disabled projected edges, and summary edge count.
- Main branch stays runnable; existing UI call path unchanged (projected edges on by default).

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section views, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: convert remaining hard-coded length labels / tooltips to display units.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
