# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Complete PatternFeature suppress list in core (features_more.py).
  Schema `suppress` array and tests are already on main.
  Wire the skip logic in _linear and _circular, then re-validate all pattern tests.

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
