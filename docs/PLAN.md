# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
Sketch-on-plane workflow polished (create on XY or selected face, enter editor). Transform gizmos and camera complete.

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; full flange features deferred until geometry kernel decision
- Phase 3 (Viewport polish): edge/face picking wired; camera orbit/pan/zoom polished; transform gizmos with parametric intent; sketch-on-plane workflow
- Phase 4 (CAM): toolpath generation, preview, multi-setup, rest machining, G-code export with lead arcs complete

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Geometry-kernel research before solid Booleans / flanges.
3. Persist new sketches into Part / FeatureHistory.
4. Continue research-first for any new major feature area.
5. Full flange features after geometry kernel lock.
