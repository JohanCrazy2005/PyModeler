# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Complete PatternFeature implementation (class, validators, mesh generation for linear/circular, FeatureHistory integration, tests).
- [x] UI: add Sweep, Loft, and Pattern support to the feature tree selection and property panel (editable distance/count/spacing/direction, sketch display).

## Next priorities
1. Improve Sweep: support arc paths, twist, and proper profile orientation along path.
2. Improve Loft: better profile alignment / resampling, ruled surfaces, or guide curves.
3. Strengthen mesh quality and Boolean operations for join/cut on swept / lofted / patterned solids.
4. Continue CAM: tool-radius compensation, adaptive stepover, or better spiral strategies.
5. Add interactive creation dialogs / menu actions for Sweep, Loft, and Pattern (so users can add them from the UI).
6. Documentation: keep research notes current before each major feature.
7. Optional: pattern suppress list, two-direction rectangular, pattern-on-path.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
