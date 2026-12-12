# Next Steps

Last updated after adding mm/in display unit preference toggle to PropertyPanel expression feedback.

## Just Completed
- PropertyPanel now has a Display units combo (mm base / in display).
- When "in" is selected, live expression feedback appends an approximate inch equivalent (value / 25.4).
- Base units remain millimeters; unit-suffix conversion and error highlighting are unchanged.
- New test covers the toggle and feedback text. Syntax verified. Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: more manufacturing helpers (joinery rules, shop drawing stubs).
5. Optional: persist unit preference across sessions or apply it more broadly (status bar, dimensions).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
