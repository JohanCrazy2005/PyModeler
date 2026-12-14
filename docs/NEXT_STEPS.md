# Next Steps

Last updated after adding optional simple section view stub to shop drawings.

## Just Completed
- Shop drawings gain an optional simple section view (`include_section_view=True` by default):
  - Rectangular AABB cut outline with light hatching lines
  - Cutting-plane arrow indicators
  - "SECTION A-A" label
- `shop_drawing_summary` reports `has_section_view`
- Unit tests cover default presence, toggle-off, and summary flag
- Main branch remains runnable; no schema changes

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (tooltips, remaining labels, feed-rate conversion).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
