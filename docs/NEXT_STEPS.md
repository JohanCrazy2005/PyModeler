# Next Steps

Last updated after refining multi-bend sweep path accuracy + volume verification in optional CadQuery bridge.

## Just Completed
- Refined `build_folded_linear_chain_sweep` path construction with exact polar arc end-points (r_n * (sin θ, 1-cos θ) rotated by heading)
- Added pure-Python `compute_centerline_path_points` for accurate multi-bend centerline
- Volume verification against expected thickness * width * flat_length (rel tolerance 5%) when solid created
- Always returns correct flat_length; never raises; graceful fallback if CadQuery missing or sweep fails
- Unit tests cover flat length, path continuity, volume expectation, multi-bend, status helpers
- Main branch remains runnable

## Immediate Next Priorities
1. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
2. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
3. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
4. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
5. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
6. Optional: expose swept solid or flat plate in UI preview when CadQuery available.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
