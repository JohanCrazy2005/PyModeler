# Next Steps

Last updated after applying display unit preference more broadly (status bar + ContourFlangeDialog spinbox).

## Just Completed
- PropertyPanel emits display_unit_changed signal when preference changes (mm/in).
- MainWindow status bar shows current display unit preference ("Ready | Display units: millimeters (mm)" or inches) and updates live.
- ContourFlangeDialog distance spinbox respects the preference: suffix and displayed default convert between mm/in (values returned in base mm).
- Added test_main_window_status_bar_shows_display_unit covering status bar reflection and update.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: more manufacturing helpers (joinery rules, shop drawing stubs).
5. Optional: apply display unit preference to more dialogs and dimension labels.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
