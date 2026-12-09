# Next Steps

Last updated after landing base flange feature.

## Just Completed
- Added schemas/flange.schema.json for BaseFlangeFeature
- Implemented BaseFlangeFeature that extrudes a closed sketch profile by thickness from a SheetMetalRule (or explicit override)
- Wired flange into FeatureHistory.recompute_meshes, FeatureTreeWidget selection, and PropertyPanel editing
- Improved extract_simple_profiles to recover closed polygons from line chains (helps rectangles)
- New unit tests in tests/test_flange.py cover schema round-trip, rule thickness, mesh generation, and Part recompute
- Main branch remains runnable

## Immediate Next Priorities
1. Edge-flange features (extend an existing edge by distance + angle with automatic bend; mesh core).
2. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
3. Further CAM polish (e.g. lead arc side selection, multi-profile support).
4. Property panel polish for remaining feature types (Sweep, Loft, Pattern) and better parameter expression support.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
