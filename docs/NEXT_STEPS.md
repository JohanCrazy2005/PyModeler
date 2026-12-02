# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Strengthen mesh quality and Boolean operations for join/cut on swept / lofted / patterned solids.
  FeatureHistory.recompute_meshes now applies mesh_boolean when operation != "new".
  Sweep / Loft / Pattern schemas and generation updated; tests added.

## Next priorities
1. Add interactive creation dialogs / menu actions for Sweep, Loft, and Pattern (so users can add them from the UI).
2. Continue CAM: tool-radius compensation, adaptive stepover, or better spiral strategies.
3. Optional: true spline path for Sweep, pattern suppress list, two-direction rectangular, pattern-on-path, guide rails for Loft.
4. Improve Boolean robustness (better repair, fallback strategies, volume checks).
5. Documentation: keep research notes current before each major feature.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
