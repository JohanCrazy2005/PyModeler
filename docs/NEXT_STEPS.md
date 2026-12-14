# Next Steps

Last updated after completing the display-unit-aware scale bar implementation for shop drawings (docs/tests were ahead of code).

## Just Completed
- Shop drawings gain an optional scale bar (`include_scale_bar=True` by default):
  - Horizontal bar with tick marks and numeric labels
  - Unit caption (mm / in) follows the user’s display-unit preference
  - Length defaults to 50 mm / 2 in and is clamped relative to view size
- `shop_drawing_summary` reports `has_scale_bar`
- Unit tests cover default presence, toggle-off, and summary flag
- Main branch remains runnable; no schema changes

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section views, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (tooltips, remaining labels, feed-rate conversion).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.