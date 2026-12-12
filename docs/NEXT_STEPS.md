# Next Steps

Last updated after adding a Pin option to the Contour Flange Flat Pattern dialog and fixing non-modal refresh across selection changes.

## Just Completed
- ContourFlangeFlatPatternDialog gains a "Pin dialog" checkbox. When pinned, the open non-modal preview stays on its current feature even if the user selects a different feature.
- PropertyPanel now calls update_feature (instead of the non-existent refresh) and respects the pin state.
- Open flat-pattern dialog auto-updates when a Contour Flange is selected (if unpinned) and on property apply.
- Syntax verified; core tests remain green. Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: further expression polish (hover docs, unit preference display, error highlighting).
4. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
5. Optional: more manufacturing helpers (joinery rules, shop drawing stubs).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
