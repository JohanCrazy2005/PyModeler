# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
Viewport 3D rendering of CAM overlays is now live (moderngl lines for toolpaths and stock boxes).

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; full flange features deferred until geometry kernel decision
- Phase 3 (Viewport polish): moderngl overlay drawing landed; camera interaction and picking still open
- Phase 4 (CAM): toolpath generation, preview, multi-setup, rest machining, and G-code export stubs complete

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Lead-in arcs and geometry-kernel research.
3. Wire robust edge/face picking into the viewport.
4. Continue research-first for any new major feature area.
