# Next Steps

Last updated after adding true constant-thickness path + sweep folded solid (optional CadQuery).

## Just Completed
- Added `build_folded_linear_chain_sweep` to optional CadQuery bridge
- Constructs centerline path with lineTo + radiusArc for bends, then sweeps rect(thickness, width) profile with isFrenet=True
- Always returns correct flat length; when CadQuery present attempts true swept solid (graceful fallback if sweep geometry fails)
- Unit tests cover correct flat length (independent of CadQuery), never-raise, swept flag
- Main branch remains runnable

## Immediate Next Priorities
1. Refine the sweep path construction for multi-bend accuracy (better arc end-point calculation, orientation, and volume verification against expected thickness*width*flat_length).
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
