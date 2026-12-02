# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Adaptive stepover for pocket strategies (reduce engagement near walls).
  Optional `adaptive_stepover` + `adaptive_outer_factor` (schema + ToolpathJob).
  Outer region of concentric / spiral / zigzag uses reduced stepover that blends
  to the nominal value inward. Contour and polar strategies unchanged.
  New tests pass; all existing toolpath tests remain green.

## Next priorities
1. True G41/G42 cutter-radius compensation option (control-side offset) as alternative to precomputed offset.
2. Optional: true spline path for Sweep, pattern suppress list, two-direction rectangular, pattern-on-path, guide rails for Loft.
3. Improve Boolean robustness (better repair, fallback strategies, volume checks).
4. Add creation dialogs for other features (Extrude, Revolve, Hole, etc.) for consistency.
5. Toolpath preview in viewport and better continuous linking for spiral strategies.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
