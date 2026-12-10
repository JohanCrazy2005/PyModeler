# Next Steps

Last updated after Contour Flange face-loop selection (viewport face boundary → polyline).

## Just Completed
- Added `extract_face_loop_polyline(mesh, face_index, open_path=True)` in sketch.py
- ContourFlangeDialog gains "Load from selected Face" button that fills the polyline from the first selected face boundary
- Unit tests cover open/closed face loops and ContourFlange mesh generation from a cube face
- Tests pass for the new helpers

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
4. STEP export (when geometry kernel allows).
5. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
