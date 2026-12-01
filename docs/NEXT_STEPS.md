# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Improve Sweep: support arc paths, twist, and proper profile orientation along path (local frame + optional twist). Schema + mesh generation + tests updated.

## Next priorities
1. Improve Loft: better profile alignment / resampling, ruled surfaces, or guide curves.
2. Strengthen mesh quality and Boolean operations for join/cut on swept / lofted / patterned solids.
3. Add interactive creation dialogs / menu actions for Sweep, Loft, and Pattern (so users can add them from the UI).
4. Continue CAM: tool-radius compensation, adaptive stepover, or better spiral strategies.
5. Optional: true spline path for Sweep, pattern suppress list, two-direction rectangular, pattern-on-path.
6. Documentation: keep research notes current before each major feature.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
