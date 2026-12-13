# Next Steps

Last updated after adding a basic title block to the shop-drawing DXF export.

## Just Completed
- Enhanced `io/shop_drawing.py` with an optional simple title block (part name, date, scale, drawn-by, units).
- Title block is a rectangle with labels drawn below the three orthographic views.
- `shop_drawing_summary` now reports `has_title_block`.
- Tests cover title-block presence and the disable flag; all green.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (projected edges from mesh, true section views, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: convert remaining hard-coded length labels / tooltips to display units.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
