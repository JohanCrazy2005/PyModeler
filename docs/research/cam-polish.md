# CAM Polish: Tool Changes, Rough/Finish Sequencing, Rest Machining

## Research Notes (2026-12-06 / updated 2026-12-17)

Fusion 360 / Autodesk Fusion and similar CAM packages support:

- Multiple tools in one program with automatic tool-change sequences (M05 spindle stop, retract to safe Z, M06 tool change, then Sxxxx M03 restart).
- Roughing + finishing operations on the same feature: larger tool / higher stepover / deeper DOC for roughing, smaller tool and tighter stepover for finishing.
- Rest machining: finishing passes that only cut residual stock left by a previous larger tool.

## Implementation in this increment

- Added optional `tool_number` (1–99, default 1) to ToolpathJob schema and class.
- Improved `MultiSetupProgram.generate()` to emit proper tool-change sequences (M05 / G00 Zsafe / M06 Tn / Sxxx M03) when tool number or diameter changes between jobs.
- Added `create_rough_finish_pair()` helper that returns a rough + finish ToolpathJob pair with distinct tools, stepovers, and DOCs.
- Rest machining polish: when `rest_machining=True` and `previous_tool_diameter > tool_diameter`, the finish path inset is increased by the approximate residual radial stock `(prev - current)/2`. A comment is emitted in the G-code and estimated length is slightly adjusted. This is a simple geometric approximation suitable for the rectangular pocket stub.
- Tests cover schema round-trip, invalid tool numbers, multi-setup tool-change G-code, the helper, and residual-aware inset / G-code comment.

- True residual volume analysis against a stock model remains a future polish item (requires a geometry kernel or explicit stock mesh).
- 2026-12-21 polish: added `compute_rest_residuals` (four corner squares) and `compute_residual_mesh` (pure prisms Mesh). ToolpathJob.generate() now emits residual-only paths + comments when rest_machining is active. MultiSetupProgram improved with job-name comments, tool-change notes, gcode round-trip, and early validation.

- 2026-12-21: True residual volume analysis against explicit stock model. Added create_stock_box and compute_residual_against_stock (Boolean cut with AABB volume fallback). Tests added.
