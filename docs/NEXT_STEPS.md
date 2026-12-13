# Next Steps

Last updated after applying display unit preference (mm/in) to more dialogs and labels.

## Just Completed
- Added `display_units` helper (get/to/from_display + suffix) using persisted QSettings preference.
- ContourFlangeDialog distance spinbox now converts value + suffix according to display unit.
- ToolpathPreviewDialog length controls (depth-of-cut, helix radius/pitch, estimated length) respect display units.
- JoineryRulesDialog thickness filter, table thickness column, and rule-edit spinboxes convert to/from display units.
- MainWindow status bar shows current display unit preference.
- Tests for the helpers added; all green.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: shop-drawing stubs / dimensioned 2D views from Part or Assembly.
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: convert remaining hard-coded length labels / tooltips to display units.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
