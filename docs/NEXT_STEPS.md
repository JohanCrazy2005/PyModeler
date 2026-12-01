# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Basic SweepFeature: schema, class, straight + polyline path mesh generation, FeatureHistory support, tests.

## Next priorities
1. LoftFeature: loft between two or more sketch profiles (simple linear interpolation of profiles).
2. Linear / Circular Pattern features that replicate existing features or meshes.
3. UI: add Sweep (and later Loft) to the feature tree / property panel so users can create them interactively.
4. Improve Sweep: support arc paths, twist, and proper profile orientation along path.
5. Strengthen mesh quality and Boolean operations for join/cut on swept solids.
6. Continue CAM: tool-radius compensation, adaptive stepover, or better spiral strategies.
7. Documentation: keep research notes current before each major feature.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
