# Next Steps

Last updated after adding shop-drawing stub (orthographic views + overall dimensions as DXF).

## Just Completed
- Added `io/shop_drawing.py` with `export_part_shop_drawing` and `shop_drawing_summary`.
- Generates three-view DXF (top/front/right) from Part body AABB with linear dimensions via ezdxf.
- Wired into Manufacturing menu: "Export Shop Drawing…".
- Tests cover empty part, cube body, and DXF creation; all green.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (projected edges, true section views, assembly views, title block).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: convert remaining hard-coded length labels / tooltips to display units.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
