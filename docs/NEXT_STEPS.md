# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Basic PatternFeature: schema, class, linear translation and circular rotation of source meshes, FeatureHistory support, tests.

## Next priorities
1. UI: add Sweep, Loft, and Pattern to the feature tree / property panel so users can create them interactively.
2. Improve Sweep: support arc paths, twist, and proper profile orientation along path.
3. Improve Loft: better profile alignment / resampling, ruled surfaces, or guide curves.
4. Strengthen mesh quality and Boolean operations for join/cut on swept / lofted / patterned solids.
5. Continue CAM: tool-radius compensation, adaptive stepover, or better spiral strategies.
6. Documentation: keep research notes current before each major feature.
7. Optional: pattern suppress list, two-direction rectangular, pattern-on-path.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
