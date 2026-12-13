# Next Steps

Last updated after adding optional title block to shop-drawing DXF export.

## Just Completed
- Extended `io/shop_drawing.py` with optional ANSI-style title block.
- New kwargs on `export_part_shop_drawing`: `include_title_block` (default True) and `title_block_info` dict.
- Title block draws on layer TITLEBLOCK only when enabled; fields include title, drawn_by, date, scale, sheet, revision, material, notes.
- Tests cover default title block, disabled title block (no TITLEBLOCK layer/string), and custom field injection.
- Main branch stays runnable; existing UI call path unchanged (title block on by default).

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (projected edges, true section views, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: convert remaining hard-coded length labels / tooltips to display units.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
