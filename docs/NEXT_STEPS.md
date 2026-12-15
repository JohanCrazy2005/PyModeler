# Next Steps

Last updated after adding coolant mode (none / flood / mist) to ToolpathJob.

## Just Completed
- ToolpathJob now has a `coolant` field (schema enum: none/flood/mist, default none).
- G-code emits M08 (flood) or M07 (mist) after spindle start and M09 before M30 when active.
- ToolpathPreviewDialog exposes a Coolant combo box that regenerates live.
- Round-trip and emission tests added and green.
- Main branch remains runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (remaining labels, status bar if more rates exposed).
7. Optional: coolant mist/flood duration or multi-setup coolant persistence.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
