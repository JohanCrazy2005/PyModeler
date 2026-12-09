# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
Sketch profile toolpaths now produce real segments. CAM lead-in/out arcs support both R and IJK formats plus variable sweep angles. Sketch-on-plane workflow complete. New sketches persist into the active Part and appear as placeholder features in history. Transform gizmos and camera complete.

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; full flange features deferred until geometry kernel decision; status reporter landed
- Phase 3 (Viewport polish): edge/face picking wired; camera orbit/pan/zoom polished; transform gizmos with parametric intent; sketch-on-plane workflow
- Phase 4 (CAM): toolpath generation, preview, multi-setup, rest machining, G-code export with lead arcs (R + IJK, variable sweep) complete

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Sketch placeholder edit/suppress/rename from feature tree.
3. Continue research-first for any new major feature area.
4. Full flange features after geometry kernel lock (mesh + optional manifold3d).
