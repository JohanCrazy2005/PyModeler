# Next Steps

Last updated after enriching ContourFlangeFeature.generate_flat_pattern with corner bend allowances and optional relief notches.

## Just Completed
- ContourFlangeFeature.generate_flat_pattern() now adds bend allowances for corner turn angles using sheet-metal helpers (bend_allowance)
- Developed total_length = sum(segment lengths) + sum(corner BAs)
- Optional rectangular relief notches placed at developed corner positions (include_reliefs flag)
- Return dict still compatible with DXF helpers; added corner_angles_deg, bend_allowances, notches keys
- Unit tests updated and extended; all pass (pytest tests/test_contour_flange.py)
- (Previously) simple rectangular strip without allowances

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
4. STEP export (when geometry kernel allows).
5. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
6. Expose contour-flange flat-pattern generation (with allowances/reliefs) in the UI / PropertyPanel or a dedicated preview dialog.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
