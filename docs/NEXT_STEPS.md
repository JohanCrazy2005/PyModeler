# Next Steps

Last updated after adding optional per-segment angle variation to ContourFlangeFeature.

## Just Completed
- ContourFlangeFeature now accepts optional angles_deg list (length = number of segments)
- Per-segment angles override the uniform angle_deg when provided
- Schema updated; to_dict / from_dict / generate_mesh support the new field
- Unit tests cover resolution, mesh generation, and round-trip of varying angles
- Tests pass (pytest tests/test_contour_flange.py)

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Contour flange from face-loop selection (viewport edge/face picking into polyline).
3. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
4. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
5. STEP export (when geometry kernel allows).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
