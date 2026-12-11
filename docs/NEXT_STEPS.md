# Next Steps

Last updated after wiring ContourFlangeFlatPatternDialog into PropertyPanel via a dedicated preview button.

## Just Completed
- PropertyPanel now shows a "Preview Contour Flat Pattern…" button when a ContourFlangeFeature is selected
- Button applies current panel values then opens ContourFlangeFlatPatternDialog with the live feature
- Unit test added for button visibility
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
4. STEP export (when geometry kernel allows).
5. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
6. Make the flat-pattern dialog non-modal and auto-refresh when PropertyPanel properties change while it is open.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
