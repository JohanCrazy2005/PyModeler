# Next Steps

Last updated after adding generate_flat_pattern to ContourFlangeFeature.

## Just Completed
- ContourFlangeFeature.generate_flat_pattern() returns a simple rectangular developed strip
- Length = sum of 3D segment lengths, width = resolved distance
- Return dict is compatible with existing flat-pattern DXF helpers (polylines key)
- Unit tests cover length/width calculation and outline geometry
- Tests pass (pytest tests/test_contour_flange.py)
- (Previously) Contour Flange dialog loads polyline from selected face boundary via extract_face_loop_polyline

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Enrich contour-flange flat pattern with corner bend allowances / reliefs using sheet-metal helpers.
3. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
4. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
5. STEP export (when geometry kernel allows).
6. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
