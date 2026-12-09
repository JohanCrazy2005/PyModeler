# Next Steps

Last updated after landing Contour Flange feature (mesh core).

## Just Completed
- Added schemas/contour_flange.schema.json
- Implemented ContourFlangeFeature: follows an open polyline (multiple edges) by generating and combining EdgeFlange-style thin rectangular solids for each segment; thickness from SheetMetalRule or override; uniform angle
- Wired contour flange into FeatureHistory (add_contour_flange + recompute_meshes)
- New unit tests in tests/test_contour_flange.py cover schema round-trip, mesh generation, Part recompute, and single-segment equivalence
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further CAM polish (e.g. lead arc side selection, multi-profile support).
3. Property panel polish for remaining feature types (Sweep, Loft, Pattern, flanges) and better parameter expression support.
4. UI support for creating Contour Flange (sketch-derived polyline or interactive point picking).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
