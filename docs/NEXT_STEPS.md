# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Improve Loft: arc-length resampling of profiles to common point count + start_offset for better alignment / reduced twist. Schema + mesh generation + tests updated. Research note added.

## Next priorities
1. Strengthen mesh quality and Boolean operations for join/cut on swept / lofted / patterned solids.
2. Add interactive creation dialogs / menu actions for Sweep, Loft, and Pattern (so users can add them from the UI).
3. Continue CAM: tool-radius compensation, adaptive stepover, or better spiral strategies.
4. Optional: true spline path for Sweep, pattern suppress list, two-direction rectangular, pattern-on-path, guide rails for Loft.
5. Documentation: keep research notes current before each major feature.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
