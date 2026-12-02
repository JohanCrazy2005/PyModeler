# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] True G41/G42 cutter-radius compensation option (controller-side offset) as alternative to precomputed offset.
  Schema `compensation` enum: none / G41 / G42.
  When G41 or G42, contour paths are emitted at the programmed feature boundary
  and the G-code inserts the compensation word after plunge + G40 after the cut.
  Default remains precomputed tool-radius offset. New tests pass; all existing
  toolpath tests remain green.

## Next priorities
1. Optional: true spline path for Sweep, pattern suppress list, two-direction rectangular, pattern-on-path, guide rails for Loft.
2. Improve Boolean robustness (better repair, fallback strategies, volume checks).
3. Add creation dialogs for other features (Extrude, Revolve, Hole, etc.) for consistency.
4. Toolpath preview in viewport and better continuous linking for spiral strategies.
5. Optional geometry kernel evaluation (if pure-Python limits become blocking).

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
