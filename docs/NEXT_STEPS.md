# Next Steps

Last updated after persisting PropertyPanel display unit preference across sessions via QSettings.

## Just Completed
- PropertyPanel Display units combo (mm/in) preference is now saved and restored using QSettings ("PyModeler"/"PyModeler", key "display_unit").
- New panel instances load the last selected preference automatically.
- Existing live expression feedback (inch equivalent when "in" selected) and unit-suffix conversion remain unchanged.
- Added test_property_panel_display_unit_persists covering save/load across instances.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: more manufacturing helpers (joinery rules, shop drawing stubs).
5. Optional: apply display unit preference more broadly (status bar, dimension labels, property spinboxes).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
