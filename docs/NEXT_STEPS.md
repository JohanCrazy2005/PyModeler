# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Add interactive creation dialogs / menu actions for Sweep, Loft, and Pattern.
  Create menu now has Sweep… / Loft… / Pattern… actions.
  Dialogs collect sketch/feature selection, parameters, and operation.
  Features are added to the current part's FeatureHistory; default sketches are created when needed.
  Tests added (skip if Qt unavailable).

## Next priorities
1. Continue CAM: tool-radius compensation, adaptive stepover, or better spiral strategies.
2. Optional: true spline path for Sweep, pattern suppress list, two-direction rectangular, pattern-on-path, guide rails for Loft.
3. Improve Boolean robustness (better repair, fallback strategies, volume checks).
4. Add creation dialogs for other features (Extrude, Revolve, Hole, etc.) for consistency.
5. Documentation: keep research notes current before each major feature.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
