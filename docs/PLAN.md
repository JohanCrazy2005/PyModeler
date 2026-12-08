# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
Sketch-profile G-code now uses true tangent lead-in and lead-out arcs.

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; full flange features deferred until geometry kernel decision
- Phase 3 (Viewport polish): moderngl overlay drawing landed; camera interaction and picking still open
- Phase 4 (CAM): toolpath generation, preview, multi-setup, rest machining, G-code export with lead arcs complete

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Geometry-kernel research before solid Booleans / flanges.
3. Wire robust edge/face picking into the viewport.
4. Continue research-first for any new major feature area.
