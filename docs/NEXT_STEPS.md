# Next Steps

Last updated after adding a display-units toggle and status-bar refresh.

## Just Completed
- Added `set_display_unit` helper that persists mm/in preference via QSettings (normalizes invalid values to mm).
- Help menu now has “Toggle Display Units (mm / in)” which switches the preference and refreshes the status bar.
- Status bar message is refreshed on startup and after a toggle.
- Pure-Python unit tests cover the new setter (including normalization).

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
5. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
6. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
7. Optional: Full B-Rep sheet-metal unfold polish / UI exposure of CadQuery path results.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
