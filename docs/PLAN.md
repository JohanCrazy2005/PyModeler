# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
Camera orbit/pan/zoom polished (right-drag orbit, middle-drag pan, wheel zoom). Edge/face picking already wired.

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; full flange features deferred until geometry kernel decision
- Phase 3 (Viewport polish): edge/face picking wired; camera orbit/pan/zoom polished
- Phase 4 (CAM): toolpath generation, preview, multi-setup, rest machining, G-code export with lead arcs complete

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Geometry-kernel research before solid Booleans / flanges.
3. Transform gizmos that respect parametric intent.
4. Continue research-first for any new major feature area.
