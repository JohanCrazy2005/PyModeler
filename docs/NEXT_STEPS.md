# Next Steps

Last updated after adding folded solid approximation + CadQuery API surface documentation.

## Just Completed
- Added `build_folded_linear_chain_approximation` to optional CadQuery bridge
- Always computes real flat length; when CadQuery present, unions successive flange boxes for a simple folded solid
- Documented exact CadQuery API still needed for true constant-thickness swept solid with rounded bends (radiusArc + rect profile + sweep)
- Unit tests cover correct flat length (independent of CadQuery), never-raise, and approximation flag
- Main branch remains runnable

## Immediate Next Priorities
1. Implement true constant-thickness path + sweep folded solid when CadQuery is available (using the documented radiusArc + sweep surface).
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
