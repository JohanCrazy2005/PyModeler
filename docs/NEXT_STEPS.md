# Immediate Next Steps

Updated after adding live incremental solving while dragging entities on the sketch canvas + residual-based entity coloring.

## Highest priority (Phase 1)
1. Improve profile extraction for extrude/revolve so solved sketches produce clean closed profiles (circles, arcs, more robust loops).
2. Viewport face/edge picking for feature selection.
3. Stronger assembly mates (fastened, planar).

## After that
- Manufacturing drawing polish.
- Parametric transform that updates sketches.

## Notes
- Dragging a free point in select mode now updates geometry and calls `sketch.solve()` live; canvas recolors entities by per-entity max residual.
- Solver stores `per_entity_max_residual` in `sketch.metadata`.
- Tests cover the solver; canvas drag is UI-level (manual verification for now).
- Keep all data validated against JSON schemas in `schemas/`.
