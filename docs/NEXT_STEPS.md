# Next Steps

Last updated after exposing ContourFlangeFeature.generate_flat_pattern in a dedicated interactive preview dialog.

## Just Completed
- ContourFlangeFeature.generate_flat_pattern fully implements corner turn-angle bend allowances (via bend_allowance) and optional rectangular relief notches
- New ContourFlangeFlatPatternDialog (Manufacturing → Contour Flange Flat Pattern…) with zoom/pan canvas, K-factor / relief controls, sample loader, and auto-load of the latest contour flange from the active part
- Unit tests for the enriched flat pattern continue to pass
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
4. STEP export (when geometry kernel allows).
5. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
6. Wire the flat-pattern dialog more tightly into PropertyPanel for a selected contour flange (live regenerate on parameter change).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
