# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Pattern suppress list: optional integer indices (0-based, including original) that are skipped when generating linear or circular pattern meshes.
  Schema property `suppress` (array of non-negative integers, default []).
  Instances listed are omitted from the combined mesh. Empty/omitted = all instances.
  Round-trip and mesh-count tests pass; existing pattern tests remain green.

## Next priorities
1. Optional: true spline path for Sweep, two-direction rectangular pattern, pattern-on-path, guide rails for Loft.
2. Improve Boolean robustness (better repair, fallback strategies, volume checks).
3. Add creation dialogs for other features (Extrude, Revolve, Hole, etc.) for consistency.
4. Toolpath preview in viewport and better continuous linking for spiral strategies.
5. Optional geometry kernel evaluation (if pure-Python limits become blocking).

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
