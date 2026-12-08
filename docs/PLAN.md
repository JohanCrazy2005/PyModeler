# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
CAM manufacturing helpers: ToolpathJob, multi-setup, rest machining, stock-driven jobs,
toolpath preview (live parameter controls), and G-code export stubs are in place.

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; full flange features deferred until geometry kernel decision
- Phase 3 (Viewport polish): overlay data model ready; actual moderngl drawing next
- Phase 4 (CAM): toolpath generation, preview, multi-setup, rest machining, and G-code export stubs complete

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Draw toolpath and stock overlays in the moderngl viewport.
3. Geometry-kernel research before true solid Booleans / flanges.
4. Continue research-first for any new major feature area.
