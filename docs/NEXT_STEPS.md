# Next Steps

Last updated after landing PropertyPanel polish for Sweep, Loft, Pattern, and flange features.

## Just Completed
- Extended PropertyPanel to display and edit Sweep (distance, twist, path_type), Loft (sections, resample, sketch_ids), Pattern (count, spacing, pattern_type), BaseFlange, EdgeFlange, and ContourFlange parameters
- Updated FeatureTreeWidget selection to instantiate ContourFlangeFeature
- Added unit tests covering Sweep and ContourFlange property editing
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further CAM polish (e.g. lead arc side selection, multi-profile support).
3. UI support for creating Contour Flange (sketch-derived polyline or interactive point picking).
4. Better parameter expression support (autocomplete, unit suffixes in property fields).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
