# PyModeler Plan

High-level roadmap derived from GOAL.md and the feature inventory.
Updated as increments land.

## Current Focus
Sketch placeholders can be opened in the editor, renamed, and individually suppressed from the feature tree. PropertyPanel is docked and supports live editing of feature parameters (including Sweep, Loft, Pattern, flanges) and sketch placeholder names, with autocomplete for parameters/functions/units. Contour Flange can now be created from the Create menu via a points dialog, loaded from a selected sketch, or from selected viewport mesh edges. CAM lead arcs support R and IJK with variable sweep and selectable G02/G03 direction; multi-profile sketch contours landed. PropertyPanel shows live expression evaluation feedback and function hints. Sketch-on-plane workflow complete. Transform gizmos and camera complete. Base flange, edge flange, and contour flange (mesh core) features landed. Helical entry parameters exist in the ToolpathJob schema; full generate() emission and UI exposure are the immediate next increments.

## Phase Status
- Phase 0 (Foundation): complete
- Phase 1 (Parametric Core): largely complete
- Phase 2 (Parts / Assemblies / Manufacturing): sheet-metal flat patterns done; base flange + edge flange + contour flange landed; B-Rep unfold next; status reporter landed
- Phase 3 (Viewport polish): edge/face picking wired; camera orbit/pan/zoom polished; transform gizmos with parametric intent; sketch-on-plane workflow; PropertyPanel docked
- Phase 4 (CAM): toolpath generation, preview, multi-setup, rest machining, G-code export with lead arcs (R + IJK, variable sweep, G02/G03 choice) complete; helical entry schema ready, generate logic and UI next

## Immediate Priorities
1. Keep main branch runnable and tests green.
2. Complete helical entry generate logic + tests in ToolpathJob, then expose in PropertyPanel / Create dialogs.
3. B-Rep sheet-metal unfold (optional CadQuery) after the mesh-core contour flange.
4. Continue research-first for any new major feature area.
