# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Optional: true spline path for Sweep, two-direction rectangular pattern, pattern-on-path, guide rails for Loft.
  Research first if major; otherwise small pure-Python increment.

## Next priorities
1. Improve Boolean robustness (better repair, fallback strategies, volume checks).
2. Add creation dialogs for other features (Extrude, Revolve, Hole, etc.) for consistency.
3. Toolpath preview in viewport and better continuous linking for spiral strategies.
4. Optional geometry kernel evaluation (if pure-Python limits become blocking).

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
