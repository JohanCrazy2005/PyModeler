# Next Steps

Last updated after making ContourFlangeFlatPatternDialog non-modal with live auto-refresh from PropertyPanel.

## Just Completed
- ContourFlangeFlatPatternDialog opened from PropertyPanel is now non-modal
- Property changes (Apply / editingFinished) automatically regenerate the open flat-pattern preview
- Unit test covers non-modal modality, visibility, and refresh-on-apply
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
4. STEP export (when geometry kernel allows).
5. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
6. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
