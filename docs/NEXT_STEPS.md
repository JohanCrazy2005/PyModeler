# Next Steps

Last updated after adding expression field hover documentation and red-border error highlighting in PropertyPanel.

## Just Completed
- PropertyPanel expression fields (distance/offset) now have detailed tooltips listing supported functions, constants, unit suffixes, and live-preview behavior.
- Invalid expressions draw a red border on the field; valid or empty input clears it. Feedback label already showed errors.
- New test covers tooltips and error-highlight styleSheet. Syntax verified. Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: more manufacturing helpers (joinery rules, shop drawing stubs).
5. Optional: unit preference display (mm vs in toggle) that affects expression feedback.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
