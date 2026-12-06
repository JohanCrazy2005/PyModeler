# CAM Polish: Tool Changes, Rough/Finish Sequencing

## Research Notes (2026-12-06)

Fusion 360 / Autodesk Fusion and similar CAM packages support:

- Multiple tools in one program with automatic tool-change sequences (M05 spindle stop, retract to safe Z, M06 tool change, then Sxxxx M03 restart).
- Roughing + finishing operations on the same feature: larger tool / higher stepover / deeper DOC for roughing, smaller tool and tighter stepover for finishing.
- Rest machining: finishing passes that only cut residual stock left by a previous larger tool.

## Implementation in this increment

- Added optional `tool_number` (1–99, default 1) to ToolpathJob schema and class.
- Improved `MultiSetupProgram.generate()` to emit proper tool-change sequences (M05 / G00 Zsafe / M06 Tn / Sxxx M03) when tool number or diameter changes between jobs.
- Added `create_rough_finish_pair()` helper that returns a rough + finish ToolpathJob pair with distinct tools, stepovers, and DOCs.
- Tests cover schema round-trip, invalid tool numbers, multi-setup tool-change G-code, and the helper.

Rest machining (true residual calculation) remains a future polish item.
