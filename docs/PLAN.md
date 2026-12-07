# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
CAM manufacturing helpers (ToolpathJob, multi-setup, rest machining, stock-driven jobs).
Next: toolpath preview polish and G-code export stubs.

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; full flange features deferred until geometry kernel decision
- Phase 3 (Viewport polish): started
- Phase 4 (CAM): research done, implementation next

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Implement a schema-validated ToolpathJob + simple contour generation from sketch profiles.
3. Wire a minimal toolpath preview.
4. Continue research-first for any new major feature area.
