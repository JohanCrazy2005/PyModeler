# Next Steps

Last updated after landing UI support for creating Contour Flange features.

## Just Completed
- Added ContourFlangeDialog (distance, angle, multi-line polyline points editor) and Create menu action
- Wired create_contour_flange to instantiate ContourFlangeFeature, add to part feature history, and refresh the tree
- Extracted pure parse_polyline_points helper for robust point input
- Main branch remains runnable; contour flange unit tests still green

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further CAM polish (e.g. lead arc side selection, multi-profile support).
3. Sketch-derived polyline extraction for Contour Flange (auto-pull open profile from active sketch).
4. Better parameter expression support (autocomplete, unit suffixes in property fields).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
