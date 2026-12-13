# Next Steps

Last updated after making shop-drawing export respect display units (mm/in scaling).

## Just Completed
- Shop-drawing DXF export now optionally scales geometry and dimensions to the persisted display unit (mm or in).
- New kwarg `display_units=True` on `export_part_shop_drawing` and `shop_drawing_summary`.
- When inches, all view coordinates, gaps, and AABB sizes are scaled by 1/25.4; title-block notes include the unit suffix.
- Summary reports both display dimensions and raw mm dimensions plus `display_unit`.
- UI export success message now shows the preferred unit.
- Tests cover inch scaling of summary and export (monkeypatched).
- Main branch stays runnable; default remains mm when preference is mm.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section views, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (tooltips, remaining labels, dimension text formatting).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
