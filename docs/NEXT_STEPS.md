# Next Steps

Last updated after exposing faceted STEP export in the File menu.

## Just Completed
- File → Export STEP… writes a pure-Python faceted STEP (ISO-10303-21) of the active viewport mesh (or a sample cube)
- Checklist item marked done at stub level
- Unit tests for the writer remain green; main branch stays runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
4. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
5. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
6. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
